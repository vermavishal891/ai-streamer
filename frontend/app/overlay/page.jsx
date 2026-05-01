"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Bot, Clock3, Gamepad2, MessageSquareText, MessagesSquare } from "lucide-react";
import { overlayViewModel, shouldSpeakCommentary } from "../../lib/overlay.mjs";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
const WS_BASE = process.env.NEXT_PUBLIC_WS_BASE_URL || "ws://localhost:8000";

export default function Overlay() {
  const [payload, setPayload] = useState({});
  const [startedAt, setStartedAt] = useState(null);
  const [now, setNow] = useState(Date.now());
  const lastSpokenRef = useRef("");

  useEffect(() => {
    let closed = false;
    const socket = new WebSocket(`${WS_BASE}/ws/overlay`);
    socket.onopen = () => socket.send("state");
    socket.onmessage = (event) => {
      const next = JSON.parse(event.data);
      if (!closed) {
        setPayload(next);
        if (next.started_at) setStartedAt(Date.parse(next.started_at));
      }
    };
    const poll = setInterval(() => {
      if (socket.readyState === WebSocket.OPEN) {
        socket.send("state");
      } else {
        fetch(`${API_BASE}/api/sessions/current`)
          .then((response) => response.json())
          .then((next) => {
            if (!closed) {
              setPayload(next);
              if (next.started_at) setStartedAt(Date.parse(next.started_at));
            }
          })
          .catch(() => {});
      }
    }, 2000);
    return () => {
      closed = true;
      clearInterval(poll);
      socket.close();
    };
  }, []);

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const elapsed = startedAt ? Math.floor((now - startedAt) / 1000) : 0;
  const vm = useMemo(() => overlayViewModel(payload, elapsed), [payload, elapsed]);

  useEffect(() => {
    if (
      typeof window === "undefined" ||
      !("speechSynthesis" in window) ||
      !shouldSpeakCommentary(lastSpokenRef.current, vm.recentCommentary)
    ) {
      return;
    }
    lastSpokenRef.current = vm.recentCommentary;
    const utterance = new SpeechSynthesisUtterance(vm.recentCommentary);
    utterance.rate = 1.05;
    utterance.pitch = 1;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  }, [vm.recentCommentary]);

  return (
    <main className="overlay-stage">
      <section className="overlay-top">
        <div className="overlay-pill wide">
          <Bot size={20} />
          <span>{vm.personalityName}</span>
        </div>
        <div className="overlay-pill">
          <Gamepad2 size={20} />
          <span>{vm.gameTitle}</span>
        </div>
        <div className="overlay-pill compact">
          <Clock3 size={20} />
          <span>{vm.timer}</span>
        </div>
      </section>
      <section className="overlay-bottom">
        <div className="commentary-strip">
          <MessageSquareText size={22} />
          <span>{vm.recentCommentary}</span>
        </div>
        <div className="overlay-side-stack">
          <div className="stats-strip">{vm.stats}</div>
          {vm.chatHighlights.length ? (
            <div className="chat-highlight-strip">
              <MessagesSquare size={18} />
              <span>{vm.chatHighlights[vm.chatHighlights.length - 1]}</span>
            </div>
          ) : null}
        </div>
      </section>
    </main>
  );
}
