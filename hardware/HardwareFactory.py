import subprocess
import sys
import os
from config.chandeliers import load_layout, outputs_of


def _set_runtime_flags(infos, configured_mode, resolved_mode):
    infos["hardwareModeConfigured"] = configured_mode
    infos["resolvedHardwareMode"] = resolved_mode
    infos["simulationMode"] = resolved_mode == "simulation"
    infos["onRaspberry"] = resolved_mode == "rpi"


def _get_channel_specs(infos=None):
    """
    The outputs of the open chandelier and the LEDs on each one.
    Returns list of dicts: [{'channel': 1, 'count': 785, 'port': 9001, 'pin': 'D21'}, ...]
    """
    if infos is None:
        infos = {}
    pins = {1: "D21"}
    return [{"channel": output, "count": count, "port": infos.get(f"led_port{output}", 9000 + output),
             "pin": infos.get(f"led_pin{output}", pins.get(output, "D18"))}
            for output, count in enumerate(outputs_of(load_layout(infos)), 1)]


def _launch_control_panel():
    """Open the panel that picks modes and transitions, unless there is no screen."""
    is_headless = (
        os.environ.get("SDL_VIDEODRIVER") == "dummy"
        or (
            sys.platform.startswith("linux")
            and not os.environ.get("DISPLAY")
            and not os.environ.get("WAYLAND_DISPLAY")
        )
    )
    if not is_headless:
        import atexit
        script_path = os.path.join(os.path.dirname(__file__), "Fake_ESP32.py")
        proc = subprocess.Popen([sys.executable, script_path, "--hud-only"])
        atexit.register(proc.terminate)


def use_light_guard(infos):
    """
    Hand the pictures to Light Guard (docs/manuals/light_guard.md). It is the only one that
    limits brightness on this road, so the engine works at 100%: otherwise two dimmers stack.
    Call it before the Listener is created, which reads `luminosity` once.
    """
    infos["HARDWARE_MODE"] = "light_guard"
    infos["luminosity"] = 100


def create_hardware(infos):
    """
    Decoupled hardware instantiator.
    Reads HARDWARE_MODE and active segment profile to inject the proper hardware interfaces.
    
    Returns:
        tuple of HardwareInterface instances (e.g. (leds1,) or (leds1, leds2))
    """
    configured_mode = infos.get("HARDWARE_MODE", "auto")
    mode = configured_mode
    if mode == "auto":
        try:
            import board
            import neopixel
            mode = "rpi"
        except Exception:
            mode = "simulation"

    channel_specs = _get_channel_specs(infos)

    if mode == "simulation":
        _set_runtime_flags(infos, configured_mode, mode)
        import hardware.Udp_Sender as Udp_Sender
        
        import atexit
        # Launch the Fake ESP32 visualizer as a background process
        script_path = os.path.join(os.path.dirname(__file__), "Fake_ESP32.py")
        proc = subprocess.Popen([sys.executable, script_path])
        atexit.register(proc.terminate)
        
        hardware_list = []
        for spec in channel_specs:
            sender = Udp_Sender.Udp_Sender("127.0.0.1", spec["port"], spec["count"])
            hardware_list.append(sender)
        return tuple(hardware_list)
        
    elif mode == "esp32":
        _set_runtime_flags(infos, configured_mode, mode)
        import hardware.Udp_Sender as Udp_Sender
        
        esp32_ip = infos.get("esp32_ip", "192.168.1.X")
        if esp32_ip == "192.168.1.X":
            raise ValueError("Invalid ESP32 IP address configured: '192.168.1.X'. Please configure esp32_ip in app_config.json")
        print(f"=== INITIALIZING ESP32 HARDWARE MODE ON IP: {esp32_ip} ({len(channel_specs)} channels) ===")
        
        _launch_control_panel()
        
        hardware_list = []
        for spec in channel_specs:
            sender = Udp_Sender.Udp_Sender(esp32_ip, spec["port"], spec["count"])
            hardware_list.append(sender)
        return tuple(hardware_list)
        
    elif mode == "light_guard":
        _set_runtime_flags(infos, configured_mode, mode)
        import hardware.Light_Guard_Sender as Light_Guard_Sender

        _launch_control_panel()
        return Light_Guard_Sender.create_strips([spec["count"] for spec in channel_specs])

    elif mode == "rpi":
        _set_runtime_flags(infos, configured_mode, mode)
        import hardware.Rpi_NeoPixels as Rpi_NeoPixels
        hardware_list = []
        for spec in channel_specs:
            strip = Rpi_NeoPixels.Rpi_NeoPixels(spec["pin"], spec["count"])
            hardware_list.append(strip)
        return tuple(hardware_list)
        
    else:
        raise ValueError(f"Unknown HARDWARE_MODE requested in config: {mode}")
