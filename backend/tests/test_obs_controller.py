from app.obs.controller import ObsController


def test_scene_bootstrap_requests_use_shared_image_frame_and_switch_program_scene():
    controller = ObsController(scene_name="AI Stream")

    requests = controller.scene_bootstrap_requests(
        overlay_url="http://frontend:3000/overlay",
        game_url="http://browser-runner:9222",
        frame_path="/stream/frame.png",
    )

    request_types = [request["requestType"] for request in requests]
    assert request_types == [
        "CreateScene",
        "CreateInput",
        "SetInputSettings",
        "SetCurrentProgramScene",
    ]
    assert requests[0]["requestData"]["sceneName"] == "AI Stream"
    assert requests[1]["requestData"]["inputKind"] == "image_source"
    assert requests[1]["requestData"]["inputName"] == "AI Stream Frame"
    assert requests[1]["requestData"]["inputSettings"]["file"] == "/stream/frame.png"
    assert requests[2]["requestData"]["inputSettings"]["file"] == "/stream/frame.png"
    assert requests[-1]["requestData"]["sceneName"] == "AI Stream"


def test_default_game_view_url_points_to_browser_runner_novnc():
    controller = ObsController(scene_name="AI Stream")

    assert controller.default_game_view_url() == (
        "http://browser-runner:6081/vnc.html?autoconnect=1&resize=scale"
    )


def test_default_stream_frame_path_points_to_shared_volume():
    controller = ObsController(scene_name="AI Stream")

    assert controller.default_stream_frame_path() == "/stream/frame.png"


def test_stream_control_requests_start_and_stop_streaming():
    controller = ObsController(scene_name="AI Stream")

    assert controller.stream_control_requests("start") == [{"requestType": "StartStream"}]
    assert controller.stream_control_requests("stop") == [{"requestType": "StopStream"}]
