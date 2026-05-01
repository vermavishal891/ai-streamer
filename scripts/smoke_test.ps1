param(
    [string]$BackendUrl = "http://localhost:8000",
    [string]$FrontendUrl = "http://localhost:3000"
)

$ErrorActionPreference = "Stop"
$runId = [guid]::NewGuid().ToString()

function Assert-Equal {
    param(
        [object]$Actual,
        [object]$Expected,
        [string]$Name
    )

    if ($Actual -ne $Expected) {
        throw "$Name failed: expected '$Expected', got '$Actual'"
    }

    Write-Host "PASS $Name"
}

function Assert-True {
    param(
        [bool]$Condition,
        [string]$Name
    )

    if (-not $Condition) {
        throw "$Name failed"
    }

    Write-Host "PASS $Name"
}

$health = Invoke-RestMethod -Uri "$BackendUrl/health"
Assert-Equal $health.status "ok" "backend health"

$dashboardStatus = (Invoke-WebRequest -Uri $FrontendUrl -UseBasicParsing).StatusCode
Assert-Equal $dashboardStatus 200 "dashboard route"

$overlayStatus = (Invoke-WebRequest -Uri "$FrontendUrl/overlay" -UseBasicParsing).StatusCode
Assert-Equal $overlayStatus 200 "overlay route"

$session = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/sessions/start" -ContentType "application/json" -Body "{}"
Assert-Equal $session.status "running" "session starts"
Assert-True ([string]::IsNullOrWhiteSpace($session.personality.name) -eq $false) "personality selected"
Assert-True ([string]::IsNullOrWhiteSpace($session.game.title) -eq $false) "game selected"

$safety = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/safety/validate" -ContentType "application/json" -Body '{"text":"That jump had the same survival rate as my crypto portfolio."}'
Assert-Equal $safety.approved $true "safe dark humor allowed"

$voice = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/voice/speak" -ContentType "application/json" -Body '{"text":"I am going to kill this boss so hard."}'
Assert-Equal $voice.approved $true "voice safety approved"
Assert-True ($voice.text -like "*delete this boss*") "voice text rewritten"

$chat = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/chat/command" -ContentType "application/json" -Body '{"message":"!personality","user_login":"smoke"}'
Assert-Equal $chat.accepted $true "chat command accepted"

$gameplay = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/gameplay/observe" -ContentType "application/json" -Body '{"screenshot_ref":"smoke","ocr_text":"Play","detected_ui":["start_button"],"score":5,"deaths":0,"progress":0.1,"actions":1,"duration":1}'
Assert-Equal $gameplay.action.action_type "click" "gameplay action plan"

$queuedChaos = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/chat/command" -ContentType "application/json" -Body '{"message":"!chaos","user_login":"smoke-chaos"}'
Assert-Equal $queuedChaos.queued_action.action "request_chaos" "chat chaos queued"

$nextChatAction = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/chat/actions/next"
Assert-Equal $nextChatAction.action "request_chaos" "chat action popped"

$strategy = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/learning/strategy-note" -ContentType "application/json" -Body '{"game_id":"smoke-game","controls":{"jump":"Space"},"logs":[{"score":5,"deaths":1,"progress":0.1,"actions":4,"duration":10},{"score":25,"deaths":0,"progress":0.6,"actions":8,"duration":20}]}'
Assert-True ([string]::IsNullOrWhiteSpace($strategy.next_run_plan) -eq $false) "strategy note"

$obsPlan = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/obs/bootstrap-plan" -ContentType "application/json" -Body '{"frame_path":"/stream/frame.png"}'
Assert-Equal $obsPlan.requests.Count 4 "obs bootstrap plan"
Assert-Equal $obsPlan.requests[1].requestData.inputKind "image_source" "obs frame input kind"

$obsBootstrap = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/obs/bootstrap" -ContentType "application/json" -Body '{"frame_path":"/stream/frame.png","dry_run":true}'
Assert-Equal $obsBootstrap.dry_run $true "obs bootstrap dry-run"

$obsStart = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/obs/start-stream" -ContentType "application/json" -Body '{"dry_run":true}'
Assert-Equal $obsStart.requests[0].requestType "StartStream" "obs start stream dry-run"

$obsStop = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/obs/stop-stream" -ContentType "application/json" -Body '{"dry_run":true}'
Assert-Equal $obsStop.requests[0].requestType "StopStream" "obs stop stream dry-run"

$eventSub = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/twitch/eventsub/chat-subscription" -ContentType "application/json" -Body '{"session_id":"session-123","dry_run":true}'
Assert-Equal $eventSub.reason "dry_run" "eventsub dry-run"
Assert-Equal $eventSub.payload.type "channel.chat.message" "eventsub chat payload"

$readiness = Invoke-RestMethod -Uri "$BackendUrl/api/system/readiness"
Assert-True ($null -ne $readiness.ready) "system readiness"

$eventSubNotificationBody = @{
    metadata = @{
        message_id = "smoke-msg-$runId"
        message_type = "notification"
        subscription_type = "channel.chat.message"
    }
    payload = @{
        event = @{
            message_id = "smoke-chat-$runId"
            chatter_user_login = "smoke"
            message = @{
                text = "!stats"
            }
        }
    }
} | ConvertTo-Json -Depth 8
$eventSubNotification = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/twitch/eventsub/message" -ContentType "application/json" -Body $eventSubNotificationBody
Assert-Equal $eventSubNotification.accepted $true "eventsub notification"

$stoppedSession = Invoke-RestMethod -Method Post -Uri "$BackendUrl/api/sessions/stop"
Assert-Equal $stoppedSession.status "stopped" "session stops"

Write-Host "Smoke test complete"
