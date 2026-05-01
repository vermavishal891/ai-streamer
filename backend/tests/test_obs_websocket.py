from app.obs.websocket_client import (
    ObsRequest,
    ObsWebSocketClient,
    ObsWebSocketProtocol,
    is_ignorable_obs_bootstrap_error,
)


def test_obs_protocol_builds_identify_message_without_auth():
    message = ObsWebSocketProtocol.identify_message(password="", hello={})

    assert message == {
        "op": 1,
        "d": {
            "rpcVersion": 1,
        },
    }


def test_obs_protocol_builds_request_envelope():
    envelope = ObsWebSocketProtocol.request_message(
        ObsRequest(
            request_type="SetCurrentProgramScene",
            request_data={"sceneName": "AI Stream"},
            request_id="req-1",
        )
    )

    assert envelope == {
        "op": 6,
        "d": {
            "requestType": "SetCurrentProgramScene",
            "requestId": "req-1",
            "requestData": {"sceneName": "AI Stream"},
        },
    }


def test_obs_protocol_auth_is_stable_for_hello_challenge():
    hello = {
        "d": {
            "authentication": {
                "salt": "salt-value",
                "challenge": "challenge-value",
            }
        }
    }

    first = ObsWebSocketProtocol.identify_message(password="secret", hello=hello)
    second = ObsWebSocketProtocol.identify_message(password="secret", hello=hello)

    assert first == second
    assert first["d"]["authentication"]


def test_obs_bootstrap_ignores_existing_scene_or_input_errors_only():
    assert is_ignorable_obs_bootstrap_error(RuntimeError("Scene already exists"))
    assert is_ignorable_obs_bootstrap_error(RuntimeError("Input already exists"))
    assert not is_ignorable_obs_bootstrap_error(RuntimeError("browser_source unsupported"))
