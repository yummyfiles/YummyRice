import importlib.machinery
import importlib.util
import pathlib
import subprocess
import unittest
from unittest.mock import patch


ROOT = pathlib.Path(__file__).resolve().parents[1]
LOADER = importlib.machinery.SourceFileLoader(
    "notification_center",
    str(ROOT / "scripts/notification-center"),
)
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
notification_center = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(notification_center)


class NotificationCenterTests(unittest.TestCase):
    def test_labels_sanitize_control_characters_and_group_by_application(self):
        entries = [
            {"app_name": "Mail", "summary": "New\nmessage", "body": "Hello\x00there"},
            {"app_name": "Mail", "summary": "Another message"},
            {"app_name": "Calendar", "summary": "Event"},
        ]

        grouped = notification_center.grouped_items(entries)
        self.assertEqual([(name, len(items)) for name, items in grouped], [("Mail", 2), ("Calendar", 1)])
        self.assertEqual(
            notification_center.notification_label(entries[0], 2),
            "[Mail · 2] New message — Hello there",
        )

    def test_history_menu_exposes_restore_and_real_empty_state(self):
        items = [{"app_name": "Mail", "summary": "Received"}]
        menu = notification_center.listing_menu(items, history=True)
        self.assertEqual(menu[0], ("Restore most recently dismissed", ("restore", None)))
        self.assertEqual(menu[1][1][0], "history-item")
        self.assertEqual(menu[-1], ("Back", ("back", None)))

        empty = notification_center.listing_menu([], history=True)
        self.assertIn(("No dismissed notifications yet", ("empty", None)), empty)

    def test_rofi_selection_is_mapped_to_the_original_menu_item(self):
        completed = subprocess.CompletedProcess(
            args=["rofi"],
            returncode=0,
            stdout="1: Dismissed history · 1\n",
            stderr="",
        )
        with patch.object(notification_center.shutil, "which", return_value="/usr/bin/rofi"), \
             patch.object(notification_center.subprocess, "run", return_value=completed) as run:
            result = notification_center.menu(
                [("Current notifications · 0", ("current", None)), ("Dismissed history · 1", ("history", None))],
                "Date and time",
            )

        self.assertEqual(result, ("history", None))
        self.assertIn("-no-custom", run.call_args.args[0])

    def test_clear_all_uses_mako_and_does_not_replace_its_history(self):
        current = [{"id": 3, "app_name": "Mail", "summary": "Received", "body": "", "actions": {}}]
        with patch.object(notification_center, "mako_json", side_effect=[current, [], [], []]), \
             patch.object(notification_center, "menu", side_effect=[("clear", None), ("close", None)]), \
             patch.object(notification_center.subprocess, "run") as run:
            notification_center.open_center()

        run.assert_called_once_with(["makoctl", "dismiss", "--all"], check=True)


if __name__ == "__main__":
    unittest.main()
