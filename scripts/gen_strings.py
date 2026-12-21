"""Generate strings.json, translations/en.json and translations/pl.json (one source)."""

import json
from pathlib import Path
import sys

OUT = Path(sys.argv[1])


def t(en, pl):
    return {"en": en, "pl": pl}


STATION = {
    "not_configured": t("Not configured", "Nieskonfigurowane"),
    "connecting": t("Connecting", "Łączenie"),
    "wrong_password": t("Wrong password", "Błędne hasło"),
    "network_not_found": t("Network not found", "Nie znaleziono sieci"),
    "connection_failed": t("Connection failed", "Błąd połączenia"),
    "connected": t("Connected", "Połączono"),
    "unknown": t("Unknown", "Nieznany"),
}
TUNNEL = {
    "waiting_for_wifi": t("Waiting for Wi-Fi", "Oczekiwanie na Wi-Fi"),
    "connecting": t("Connecting", "Łączenie"),
    "dns_failed": t("Internet unreachable (DNS)", "Brak internetu (DNS)"),
    "server_not_found": t("Server not found", "Nie znaleziono serwera"),
    "connection_broken": t("Connection broken", "Połączenie przerwane"),
    "connected": t("Connected", "Połączono"),
    "disabled": t("Disabled", "Wyłączone"),
    "unknown": t("Unknown", "Nieznany"),
}
RESTART = {
    "off": t("Off", "Wyłączony"),
    "on": t("On", "Włączony"),
    "last_state": t("Last state", "Ostatni stan"),
    "opposite_state": t("Opposite state", "Stan przeciwny"),
}
CONTROL = {
    "segmented_shutter": t("Segmented shutter", "Roleta segmentowa"),
    "no_positioning": t("Without positioning", "Bez pozycjonowania"),
    "tilt_shutter": t("Tilt shutter (venetian blind)", "Żaluzja z lamelami"),
    "window_opener": t("Window opener", "Otwieracz okna"),
    "material_shutter": t("Material shutter", "Roleta materiałowa"),
    "awning": t("Awning", "Markiza"),
    "screen": t("Screen", "Ekran"),
    "curtain_no_positioning": t("Curtain without positioning", "Zasłona bez pozycjonowania"),
    "roof_segmented_shutter": t("Roof shutter", "Roleta dachowa"),
    "servomotor": t("Servomotor", "Siłownik"),
    "curtain_one_sided": t("Curtain, one-sided", "Zasłona jednostronna"),
    "curtain_two_sided": t("Curtain, two-sided", "Zasłona dwustronna"),
    "tilt_only": t("Tilt only", "Tylko lamele"),
    "pergola_roof": t("Pergola roof", "Dach pergoli"),
    "pergola_roof_tilt_only": t("Pergola roof, tilt only", "Dach pergoli, tylko lamele"),
}
BUTTON_MODE = {
    "none": t("None", "Brak"),
    "on_off_full": t("On/off (100%)", "Wł./wył. (100%)"),
    "on_off_last": t("On/off (last brightness)", "Wł./wył. (ostatnia jasność)"),
    "on_off_full_dimming": t("On/off (100%) with dimming", "Wł./wył. (100%) ze ściemnianiem"),
    "on_off_last_dimming": t(
        "On/off (last brightness) with dimming", "Wł./wył. (ostatnia jasność) ze ściemnianiem"
    ),
}
LED_OUT = {
    "linearized_pwm": t("Linearized PWM", "PWM zlinearyzowany"),
    "linearized_inverted_pwm": t("Linearized inverted PWM", "PWM zlinearyzowany odwrócony"),
    "linear_pwm": t("Linear PWM", "PWM liniowy"),
    "linearized_cc_pwm": t("Linearized CC PWM", "PWM zlinearyzowany CC"),
}
COLOR_MODE = {
    "rgbw": t("RGBW", "RGBW"),
    "rgb": t("RGB", "RGB"),
    "mono": t("Mono (4 channels)", "Mono (4 kanały)"),
    "rgb_or_w": t("RGB or W", "RGB lub W"),
    "ct": t("Colour temperature", "Temperatura barwowa"),
    "ct_x2": t("Colour temperature ×2", "Temperatura barwowa ×2"),
}
REACTION = {
    "none": t("No reaction", "Brak reakcji"),
    "while_pressed": t("Brighter while pressed", "Jaśniej podczas naciśnięcia"),
    "while_active": t(
        "Brighter while output is on (or cover moves)",
        "Jaśniej, gdy wyjście włączone (lub roleta w ruchu)",
    ),
}
TRIGGER = {
    "short_click": t("Short click", "Krótkie kliknięcie"),
    "long_click": t("Long click", "Długie kliknięcie"),
    "falling_edge": t("Falling edge (release)", "Zbocze opadające (puszczenie)"),
    "rising_edge": t("Rising edge (press)", "Zbocze narastające (wciśnięcie)"),
    "any_edge": t("Any edge", "Dowolne zbocze"),
    "periodic": t("Periodic timer", "Timer cykliczny"),
    "power_above": t("Power above threshold", "Moc powyżej progu"),
    "power_below": t("Power below threshold", "Moc poniżej progu"),
}
ACTION = {
    "switch_on": t("Switch on", "Włącz"),
    "switch_off": t("Switch off", "Wyłącz"),
    "toggle": t("Toggle", "Przełącz"),
    "direct": t("Follow input", "Kopiuj stan wejścia"),
    "invert": t("Follow input inverted", "Odwróć stan wejścia"),
    "switch_on_for_time": t("Switch on for time", "Włącz na czas"),
    "http_get": t("Call URL (HTTP GET)", "Wywołaj URL (HTTP GET)"),
    "http_get_mdns": t(
        "Call URL on a BleBox device (mDNS)", "Wywołaj URL urządzenia BleBox (mDNS)"
    ),
    "notification": t("Push notification (cloud)", "Powiadomienie push (chmura)"),
}


def states(m, lang):
    return {"state": {k: v[lang] for k, v in m.items()}}


def build(lang):
    L = lambda en, pl: en if lang == "en" else pl
    ent = {
        "switch": {
            "cloud_tunnel": {"name": L("Cloud connection", "Połączenie z chmurą")},
            "cloud_event_log": {"name": L("Cloud event log", "Dziennik zdarzeń w chmurze")},
            "status_led": {"name": L("Status LED", "Dioda statusu")},
            "button_backlight": {"name": L("Button backlight", "Podświetlenie przycisków")},
            "power_measuring": {"name": L("Power measuring", "Pomiar mocy")},
            "swap_direction": {"name": L("Swap direction", "Zamień kierunek")},
            "swap_inputs": {"name": L("Swap inputs", "Zamień wejścia")},
            "access_point": {"name": L("Wi-Fi access point", "Punkt dostępowy Wi-Fi")},
        },
        "select": {
            "state_after_restart": {
                "name": L("State after power loss", "Stan po zaniku zasilania"),
                **states(RESTART, lang),
            },
            "state_after_restart_relay": {
                "name": L("{relay} state after power loss", "{relay} – stan po zaniku zasilania"),
                **states(RESTART, lang),
            },
            "output_mode": {
                "name": L("Output mode", "Tryb wyjść"),
                "state": {
                    "independent": L("Independent", "Niezależne"),
                    "push_pull": L("Only one at a time", "Tylko jedno naraz"),
                },
            },
            "buttons_led_reaction": {
                "name": L("Button LED reaction", "Reakcja diod przycisków"),
                **states(REACTION, lang),
            },
            "control_type": {"name": L("Control type", "Typ sterowania"), **states(CONTROL, lang)},
            "button_mode": {
                "name": L("Button mode", "Tryb przycisku"),
                **states(BUTTON_MODE, lang),
            },
            "led_output_mode": {
                "name": L("Output signal", "Sygnał wyjściowy"),
                **states(LED_OUT, lang),
            },
            "pwm_frequency": {"name": L("PWM frequency (Hz)", "Częstotliwość PWM (Hz)")},
            "color_mode": {"name": L("Colour mode", "Tryb koloru"), **states(COLOR_MODE, lang)},
        },
        "number": {
            "overload_threshold": {"name": L("Overload threshold", "Próg przeciążenia")},
            "move_timeout": {"name": L("Move timeout", "Maksymalny czas ruchu")},
            "limit_threshold": {
                "name": L("End-stop detection threshold", "Próg wykrywania krańcówki")
            },
            "soft_start": {"name": L("Soft start", "Łagodny start")},
            "reverse_move": {"name": L("Reverse move", "Ruch wsteczny")},
            "slow_mode_power": {"name": L("Slow mode power", "Moc trybu wolnego")},
            "tilt_min_angle": {"name": L("Tilt minimum angle", "Minimalny kąt lameli")},
            "tilt_max_angle": {"name": L("Tilt maximum angle", "Maksymalny kąt lameli")},
            "default_for_time": {"name": L("On-for-time default", "Domyślny czas włączenia")},
            "default_for_time_relay": {
                "name": L("{relay} on-for-time default", "{relay} – domyślny czas włączenia")
            },
        },
        "text": {
            "buttons_led_color": {"name": L("Button LED colour", "Kolor diod przycisków")},
            "button_backlight_color": {
                "name": L("Button backlight colour", "Kolor podświetlenia przycisków")
            },
        },
        "sensor": {
            "wifi_ssid": {"name": L("Wi-Fi network", "Sieć Wi-Fi")},
            "wifi_bssid": {"name": L("Wi-Fi access point MAC", "MAC punktu dostępowego Wi-Fi")},
            "wifi_channel": {"name": L("Wi-Fi channel", "Kanał Wi-Fi")},
            "wifi_status": {"name": L("Wi-Fi status", "Status Wi-Fi"), **states(STATION, lang)},
            "cloud_status": {"name": L("Cloud status", "Status chmury"), **states(TUNNEL, lang)},
            "last_restart": {"name": L("Last restart", "Ostatni restart")},
            "api_level": {"name": L("API level", "Poziom API")},
            "max_move_time_up": {"name": L("Full opening time", "Czas pełnego otwarcia")},
            "max_move_time_down": {"name": L("Full closing time", "Czas pełnego zamknięcia")},
            "tilt_time_up": {"name": L("Tilt opening time", "Czas obrotu lameli w górę")},
            "tilt_time_down": {"name": L("Tilt closing time", "Czas obrotu lameli w dół")},
            "motor_start_delay": {"name": L("Motor start delay", "Opóźnienie startu silnika")},
            "actions": {
                "name": L("Configured actions", "Skonfigurowane akcje"),
                "unit_of_measurement": L("actions", "akcji"),
            },
        },
        "binary_sensor": {
            "overload_protection": {
                "name": L("Overload protection", "Zabezpieczenie przeciążeniowe")
            },
            "power_measuring_calibrated": {
                "name": L("Power measuring calibrated", "Pomiar mocy skalibrowany")
            },
            "shutter_calibrated": {"name": L("Calibrated", "Skalibrowana")},
            "wifi_lag": {"name": L("Wi-Fi lag", "Opóźnienia Wi-Fi")},
            "cloud_lag": {"name": L("Cloud lag", "Opóźnienia chmury")},
        },
    }

    def fld(name, desc):
        return {"name": name, "description": desc}

    dev = fld(
        L("Device", "Urządzenie"),
        L(
            "A BleBox device extended by BleBox Extras.",
            "Urządzenie BleBox rozszerzone przez BleBox Extras.",
        ),
    )
    slot = fld(
        L("Slot", "Slot"),
        L(
            "Action slot number, as returned by Get actions.",
            "Numer slotu akcji, jak w wyniku Pobierz akcje.",
        ),
    )
    services = {
        "get_actions": {
            "name": L("Get actions", "Pobierz akcje"),
            "description": L(
                "Returns the action slots configured on the device, URLs included.",
                "Zwraca akcje skonfigurowane w urządzeniu, łącznie z adresami URL.",
            ),
            "fields": {
                "device_id": dev,
                "include_empty": fld(
                    L("Include empty slots", "Uwzględnij puste sloty"),
                    L("Also list unused slots.", "Pokaż również nieużywane sloty."),
                ),
            },
        },
        "set_action": {
            "name": L("Set action", "Ustaw akcję"),
            "description": L(
                "Creates an action in a free slot, or changes the given slot. Fields left out keep their value.",
                "Tworzy akcję w wolnym slocie lub zmienia wskazany slot. Pominięte pola zachowują wartość.",
            ),
            "fields": {
                "device_id": dev,
                "slot": fld(
                    L("Slot", "Slot"),
                    L(
                        "Slot to change. Leave out to use the first free slot.",
                        "Slot do zmiany. Pomiń, aby użyć pierwszego wolnego.",
                    ),
                ),
                "name": fld(
                    L("Name", "Nazwa"),
                    L("Name shown in the wBox app.", "Nazwa widoczna w aplikacji wBox."),
                ),
                "input": fld(
                    L("Input", "Wejście"),
                    L(
                        "Physical input (button), counted from 1.",
                        "Wejście fizyczne (przycisk), liczone od 1.",
                    ),
                ),
                "trigger": fld(
                    L("Trigger", "Wyzwalacz"), L("What starts the action.", "Co uruchamia akcję.")
                ),
                "action": fld(
                    L("Action", "Akcja"), L("What the device does.", "Co robi urządzenie.")
                ),
                "url": fld(
                    L("URL", "URL"),
                    L(
                        "Address to call, for the URL actions.",
                        "Adres do wywołania (dla akcji URL).",
                    ),
                ),
                "relay": fld(
                    L("Relay", "Przekaźnik"),
                    L(
                        "Relay (output) for relay actions, counted from 1.",
                        "Przekaźnik (wyjście) dla akcji przekaźnika, liczony od 1.",
                    ),
                ),
                "for_time": fld(
                    L("For time", "Na czas"),
                    L("Duration for Switch on for time.", "Czas dla akcji Włącz na czas."),
                ),
                "trigger_param": fld(
                    L("Trigger parameter", "Parametr wyzwalacza"),
                    L(
                        "Period in seconds (periodic) or power in W (power triggers).",
                        "Okres w sekundach (timer) lub moc w W (wyzwalacze mocy).",
                    ),
                ),
                "interval": fld(
                    L("Interval", "Interwał"),
                    L(
                        "Power triggers: re-check interval.",
                        "Wyzwalacze mocy: interwał sprawdzania.",
                    ),
                ),
                "throttle": fld(
                    L("Throttle", "Ograniczenie"),
                    L(
                        "Power triggers: minimum time between calls.",
                        "Wyzwalacze mocy: minimalny odstęp między wywołaniami.",
                    ),
                ),
            },
        },
        "delete_action": {
            "name": L("Delete action", "Usuń akcję"),
            "description": L("Clears an action slot.", "Czyści slot akcji."),
            "fields": {"device_id": dev, "slot": slot},
        },
        "patch_settings": {
            "name": L("Patch settings", "Zmień ustawienia"),
            "description": L(
                "Sends a raw partial settings object to /api/settings/set, for settings without an entity.",
                "Wysyła surowy, częściowy obiekt ustawień do /api/settings/set – dla ustawień bez encji.",
            ),
            "fields": {
                "device_id": dev,
                "settings": fld(
                    L("Settings", "Ustawienia"),
                    L(
                        "Partial settings object, as in /api/settings/state.",
                        "Częściowy obiekt ustawień, jak w /api/settings/state.",
                    ),
                ),
            },
        },
    }
    exceptions = {
        "blebox_entry_missing": L(
            "The BleBox integration entry this device belonged to was removed. Delete this entry.",
            "Wpis integracji BleBox dla tego urządzenia został usunięty. Usuń ten wpis.",
        ),
        "blebox_entry_not_loaded": L(
            "Waiting for the BleBox integration to load the device.",
            "Oczekiwanie na załadowanie urządzenia przez integrację BleBox.",
        ),
        "blebox_device_missing": L(
            "The BleBox device is not in the device registry yet.",
            "Urządzenia BleBox nie ma jeszcze w rejestrze urządzeń.",
        ),
        "device_mismatch": L(
            "{host} is now a different device ({found}).",
            "Pod adresem {host} jest teraz inne urządzenie ({found}).",
        ),
        "invalid_option": L("Unknown option {option}.", "Nieznana opcja {option}."),
        "below_minimum": L(
            "The device accepts {off} (off) or at least {minimum}.",
            "Urządzenie przyjmuje {off} (wyłączone) lub co najmniej {minimum}.",
        ),
        "device_not_extended": L(
            "Device {device_id} is not set up in BleBox Extras.",
            "Urządzenie {device_id} nie jest skonfigurowane w BleBox Extras.",
        ),
        "no_actions": L("This device has no actions engine.", "To urządzenie nie obsługuje akcji."),
        "no_free_slot": L("All action slots are in use.", "Wszystkie sloty akcji są zajęte."),
        "unknown_slot": L("The device has no slot {slot}.", "Urządzenie nie ma slotu {slot}."),
        "trigger_and_action_required": L(
            "A new action needs a trigger and an action.", "Nowa akcja wymaga wyzwalacza i akcji."
        ),
        "url_required": L("URL actions need a URL.", "Akcje URL wymagają adresu URL."),
        "unknown_input": L(
            "Input {input} does not exist: the device has {count}.",
            "Wejście {input} nie istnieje: urządzenie ma {count}.",
        ),
        "trigger_not_supported": L(
            "The device does not support trigger {trigger} here.",
            "Urządzenie nie obsługuje tutaj wyzwalacza {trigger}.",
        ),
        "action_not_supported": L(
            "The device does not allow action {action} with trigger {trigger}.",
            "Urządzenie nie pozwala na akcję {action} z wyzwalaczem {trigger}.",
        ),
    }
    return {
        "config": {
            "flow_title": "{name}",
            "step": {
                "user": {
                    "title": L("Extend a BleBox device", "Rozszerz urządzenie BleBox"),
                    "description": L(
                        "Pick a device already set up in the BleBox integration. Settings, diagnostics and actions are added to that device.",
                        "Wybierz urządzenie skonfigurowane w integracji BleBox. Ustawienia, diagnostyka i akcje zostaną dodane do tego urządzenia.",
                    ),
                    "data": {"blebox_entry_id": L("BleBox device", "Urządzenie BleBox")},
                },
                "confirm": {
                    "title": L("Extend {name}?", "Rozszerzyć {name}?"),
                    "description": L(
                        "Add settings, diagnostics and actions for {name} ({host}).",
                        "Dodać ustawienia, diagnostykę i akcje dla {name} ({host})?",
                    ),
                },
            },
            "abort": {
                "no_devices": L(
                    "Every BleBox device is already extended, or there is none.",
                    "Wszystkie urządzenia BleBox są już rozszerzone lub nie ma żadnego.",
                ),
                "already_configured": L(
                    "This device is already extended.", "To urządzenie jest już rozszerzone."
                ),
            },
        },
        "entity": ent,
        "exceptions": {k: {"message": v} for k, v in exceptions.items()},
        "services": services,
        "selector": {
            "trigger": {"options": {k: v[lang] for k, v in TRIGGER.items()}},
            "action": {"options": {k: v[lang] for k, v in ACTION.items()}},
        },
    }


for name, lang in (
    ("strings.json", "en"),
    ("translations/en.json", "en"),
    ("translations/pl.json", "pl"),
):
    (OUT / name).write_text(
        json.dumps(build(lang), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
print("ok")
