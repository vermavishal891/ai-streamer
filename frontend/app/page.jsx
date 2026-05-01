"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  Bot,
  Gamepad2,
  Mic2,
  Play,
  Radio,
  RefreshCw,
  Settings,
  ShieldCheck,
  Square,
  Zap
} from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function api(path, options) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || response.statusText);
  }
  return response.json();
}

function speakInBrowser(text) {
  if (typeof window === "undefined" || !("speechSynthesis" in window) || !text) {
    return;
  }
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.rate = 1.05;
  utterance.pitch = 1;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
}

export default function Dashboard() {
  const [config, setConfig] = useState(null);
  const [configDraft, setConfigDraft] = useState(null);
  const [configDirty, setConfigDirty] = useState(false);
  const configDirtyRef = useRef(false);
  const [session, setSession] = useState(null);
  const [stats, setStats] = useState(null);
  const [readiness, setReadiness] = useState(null);
  const [safetyText, setSafetyText] = useState(
    "That jump had the same survival rate as my crypto portfolio."
  );
  const [voiceText, setVoiceText] = useState(
    "I am going to kill this boss so hard."
  );
  const [safetyResult, setSafetyResult] = useState(null);
  const [voiceResult, setVoiceResult] = useState(null);
  const [opsResult, setOpsResult] = useState(null);
  const [error, setError] = useState("");

  const cards = useMemo(
    () => [
      {
        label: "Personality",
        value: session?.personality?.name || "Idle",
        icon: Bot
      },
      {
        label: "Game",
        value: session?.game?.title || "No game selected",
        icon: Gamepad2
      },
      {
        label: "Voice",
        value: config?.voice_provider || "mock",
        icon: Mic2
      },
      {
        label: "Safety",
        value: config?.safety_mode || "strict",
        icon: ShieldCheck
      },
      {
        label: "Runtime",
        value: readiness?.ready ? "Ready" : "Needs keys",
        icon: Activity
      }
    ],
    [config, readiness, session]
  );

  async function refresh() {
    setError("");
    const [nextConfig, nextStats, nextReadiness] = await Promise.all([
      api("/api/config"),
      api("/api/stats"),
      api("/api/system/readiness")
    ]);
    setConfig(nextConfig);
    if (!configDirtyRef.current) {
      setConfigDraft(nextConfig);
    }
    setStats(nextStats);
    setReadiness(nextReadiness);
    const current = await api("/api/sessions/current").catch(() => null);
    setSession(current);
  }

  async function start() {
    setError("");
    setSession(await api("/api/sessions/start", { method: "POST", body: "{}" }));
    setStats(await api("/api/stats"));
  }

  async function stop() {
    setError("");
    setSession(await api("/api/sessions/stop", { method: "POST" }));
    setStats(await api("/api/stats"));
  }

  async function nextGame() {
    setError("");
    setSession(await api("/api/games/next", { method: "POST" }));
    setStats(await api("/api/stats"));
  }

  async function validateSafety() {
    setError("");
    setSafetyResult(
      await api("/api/safety/validate", {
        method: "POST",
        body: JSON.stringify({ text: safetyText })
      })
    );
  }

  async function speakVoice() {
    setError("");
    const result = await api("/api/voice/speak", {
      method: "POST",
      body: JSON.stringify({ text: voiceText })
    });
    setVoiceResult(result);
    speakInBrowser(result.text);
    await refresh();
  }

  async function twitchOAuth() {
    setError("");
    setOpsResult(await api("/api/twitch/oauth-url"));
  }

  function updateConfigDraft(field, value) {
    setConfigDirty(true);
    configDirtyRef.current = true;
    setConfigDraft((current) => ({ ...(current || {}), [field]: value }));
  }

  async function saveConfig() {
    setError("");
    const payload = {
      ...configDraft,
      total_stream_time: Number(configDraft.total_stream_time),
      number_of_games: Number(configDraft.number_of_games),
      time_per_game: Number(configDraft.time_per_game)
    };
    const nextConfig = await api("/api/config", {
      method: "PUT",
      body: JSON.stringify(payload)
    });
    setConfig(nextConfig);
    setConfigDraft(nextConfig);
    setConfigDirty(false);
    configDirtyRef.current = false;
  }

  async function obsPlan() {
    setError("");
    setOpsResult(
      await api("/api/obs/bootstrap-plan", {
        method: "POST",
        body: JSON.stringify({
          frame_path: "/stream/frame.png"
        })
      })
    );
  }

  async function obsApply() {
    setError("");
    setOpsResult(
      await api("/api/obs/bootstrap", {
        method: "POST",
        body: JSON.stringify({
          frame_path: "/stream/frame.png",
          dry_run: false
        })
      })
    );
  }

  async function obsStartStream() {
    setError("");
    setOpsResult(
      await api("/api/obs/start-stream", {
        method: "POST",
        body: JSON.stringify({ dry_run: false })
      })
    );
  }

  async function obsStopStream() {
    setError("");
    setOpsResult(
      await api("/api/obs/stop-stream", {
        method: "POST",
        body: JSON.stringify({ dry_run: false })
      })
    );
  }

  useEffect(() => {
    refresh().catch((err) => setError(err.message));
    const id = setInterval(() => {
      refresh().catch(() => {});
    }, 5000);
    return () => clearInterval(id);
  }, []);

  return (
    <main className="dashboard-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">AI Streamer</p>
          <h1>Autonomous Stream Control</h1>
        </div>
        <div className="topbar-actions">
          <button className="icon-button" onClick={() => refresh().catch((err) => setError(err.message))} title="Refresh">
            <RefreshCw size={18} />
          </button>
          <button className="primary-button" onClick={() => start().catch((err) => setError(err.message))}>
            <Play size={18} /> Start
          </button>
          <button className="danger-button" onClick={() => stop().catch((err) => setError(err.message))}>
            <Square size={18} /> Stop
          </button>
        </div>
      </header>

      {error ? <div className="error-strip">{error}</div> : null}

      <section className="status-grid">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <article className="metric-card" key={card.label}>
              <Icon size={20} />
              <span>{card.label}</span>
              <strong>{card.value}</strong>
            </article>
          );
        })}
      </section>

      <section className="control-grid">
        <div className="panel">
          <div className="panel-heading">
            <Activity size={19} />
            <h2>Session</h2>
          </div>
          <dl className="details">
            <div>
              <dt>Status</dt>
              <dd>{session?.status || "idle"}</dd>
            </div>
            <div>
              <dt>OBS Scene</dt>
              <dd>{config?.obs_scene || "AI Stream"}</dd>
            </div>
            <div>
              <dt>Games Played</dt>
              <dd>{stats?.games_played ?? 0}</dd>
            </div>
            <div>
              <dt>Best Score</dt>
              <dd>{stats?.best_score ?? 0}</dd>
            </div>
          </dl>
          <button className="secondary-button" onClick={() => nextGame().catch((err) => setError(err.message))}>
            <Gamepad2 size={18} /> Next Game
          </button>
        </div>

        <div className="panel">
          <div className="panel-heading">
            <Settings size={19} />
            <h2>Stream Config</h2>
          </div>
          <div className="form-grid">
            <label>
              Stream Seconds
              <input
                type="number"
                min="60"
                value={configDraft?.total_stream_time ?? 10800}
                onChange={(event) => updateConfigDraft("total_stream_time", event.target.value)}
              />
            </label>
            <label>
              Games
              <input
                type="number"
                min="1"
                value={configDraft?.number_of_games ?? 6}
                onChange={(event) => updateConfigDraft("number_of_games", event.target.value)}
              />
            </label>
            <label>
              Seconds/Game
              <input
                type="number"
                min="30"
                value={configDraft?.time_per_game ?? 1800}
                onChange={(event) => updateConfigDraft("time_per_game", event.target.value)}
              />
            </label>
            <label>
              Personality Mode
              <select
                value={configDraft?.personality_mode ?? "daily"}
                onChange={(event) => updateConfigDraft("personality_mode", event.target.value)}
              >
                <option value="daily">Daily</option>
                <option value="dynamic">Dynamic</option>
                <option value="manual">Manual</option>
              </select>
            </label>
            <label>
              Manual Personality
              <select
                value={configDraft?.manual_personality ?? ""}
                onChange={(event) => updateConfigDraft("manual_personality", event.target.value || null)}
              >
                <option value="">Schedule</option>
                <option value="tryhard_coach">Tryhard Coach</option>
                <option value="overconfident_noob">Overconfident Noob</option>
                <option value="chill_philosopher">Chill Philosopher</option>
                <option value="rage_lite_comedian">Rage-lite Comedian</option>
                <option value="speedrunner_goblin">Speedrunner Goblin</option>
              </select>
            </label>
            <label>
              Humor
              <select
                value={configDraft?.humor_level ?? "max_edge_safe"}
                onChange={(event) => updateConfigDraft("humor_level", event.target.value)}
              >
                <option value="max_edge_safe">Max Edge Safe</option>
                <option value="twitch_safe_edgy">Twitch Safe Edgy</option>
                <option value="conservative">Conservative</option>
              </select>
            </label>
          </div>
          <button className="secondary-button" onClick={() => saveConfig().catch((err) => setError(err.message))}>
            <Settings size={18} /> {configDirty ? "Save Changes" : "Save Config"}
          </button>
        </div>

        <div className="panel">
          <div className="panel-heading">
            <ShieldCheck size={19} />
            <h2>Dark Humor Filter</h2>
          </div>
          <textarea value={safetyText} onChange={(event) => setSafetyText(event.target.value)} />
          <button className="secondary-button" onClick={() => validateSafety().catch((err) => setError(err.message))}>
            <Zap size={18} /> Validate
          </button>
          {safetyResult ? (
            <div className={safetyResult.approved ? "safety-pass" : "safety-block"}>
              {safetyResult.text}
            </div>
          ) : null}
        </div>

        <div className="panel">
          <div className="panel-heading">
            <Mic2 size={19} />
            <h2>Voice</h2>
          </div>
          <textarea value={voiceText} onChange={(event) => setVoiceText(event.target.value)} />
          <button className="secondary-button" onClick={() => speakVoice().catch((err) => setError(err.message))}>
            <Mic2 size={18} /> Speak
          </button>
          {voiceResult ? (
            <div className={voiceResult.approved ? "safety-pass" : "safety-block"}>
              {voiceResult.text}
            </div>
          ) : null}
        </div>

        <div className="panel">
          <div className="panel-heading">
            <Radio size={19} />
            <h2>Stream Integrations</h2>
          </div>
          <div className="button-row">
            <button className="secondary-button" onClick={() => obsPlan().catch((err) => setError(err.message))}>
              <Activity size={18} /> OBS Plan
            </button>
            <button className="secondary-button" onClick={() => obsApply().catch((err) => setError(err.message))}>
              <Radio size={18} /> OBS Apply
            </button>
            <button className="secondary-button" onClick={() => obsStartStream().catch((err) => setError(err.message))}>
              <Radio size={18} /> Go Live
            </button>
            <button className="secondary-button" onClick={() => obsStopStream().catch((err) => setError(err.message))}>
              <Square size={18} /> End Live
            </button>
            <button className="secondary-button" onClick={() => twitchOAuth().catch((err) => setError(err.message))}>
              <Radio size={18} /> Twitch OAuth
            </button>
          </div>
          {readiness && !readiness.ready ? (
            <div className="safety-block">
              Missing: {readiness.missing.join(", ")}
            </div>
          ) : null}
          {opsResult ? (
            <pre className="result-box">{JSON.stringify(opsResult, null, 2)}</pre>
          ) : (
            <div className="empty-box">Integration output appears here.</div>
          )}
        </div>
      </section>

      <section className="live-monitor">
        <div className="panel-heading">
          <Gamepad2 size={19} />
          <h2>Live Game View</h2>
        </div>
        <iframe
          title="Live browser runner"
          src="http://localhost:6081/vnc.html?autoconnect=1&resize=scale"
        />
      </section>
    </main>
  );
}
