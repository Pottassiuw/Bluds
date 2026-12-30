"""Process-level acceptance tests for the local owner API."""

import json
import os
import socket
from pathlib import Path
import subprocess
import tempfile
import time
import unittest


class LocalDaemonTest(unittest.TestCase):
    def setUp(self):
        self.bluds = str(Path(os.environ.get("BLUDS_BIN", "build/bluds")).resolve())
        workspace = tempfile.TemporaryDirectory(prefix="bluds-")
        self.addCleanup(workspace.cleanup)
        self.directory = Path(workspace.name)
        self.split_uids = os.environ.get("BLUDS_TEST_SPLIT_UIDS") == "1"
        self.owner_uid = 2 if self.split_uids else os.getuid()
        self.state = self.directory / "state"
        self.state.mkdir(mode=0o700)
        self.runtime = self.directory / "run"
        self.runtime.mkdir(mode=0o750)
        if self.split_uids:
            self.directory.chmod(0o711)
            os.chown(self.state, 1, 1)
            os.chown(self.runtime, 1, 1)
        self.socket = self.runtime / "owner.sock"
        self.reply = self.state / "test-reply"
        self.daemon = None
        self.addCleanup(self.stop_daemon)

    def identity(self, uid):
        return dict(user=uid, group=1, extra_groups=[]) if self.split_uids else {}

    def cli(self, *args, uid=None):
        return subprocess.run(
            [self.bluds, *args, "--socket", str(self.socket)],
            text=True,
            capture_output=True,
            timeout=5,
            **self.identity(self.owner_uid if uid is None else uid),
        )

    def stop_daemon(self):
        if self.daemon is not None:
            if self.daemon.poll() is None:
                self.daemon.kill()
            self.daemon.communicate(timeout=5)
            self.daemon = None

    def spawn_daemon(self, *options, owner_uid=None):
        return subprocess.Popen(
            [
                self.bluds, "daemon", "--state-dir", str(self.state),
                "--socket", str(self.socket), "--owner-uid",
                str(self.owner_uid if owner_uid is None else owner_uid), *options,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            **self.identity(1),
        )

    def start_daemon(self, *options):
        self.daemon = self.spawn_daemon(*options)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.daemon.poll() is not None:
                self.fail(f"daemon exited during startup: {self.daemon.stderr.read()}")
            result = self.cli("status")
            if result.returncode == 0:
                return json.loads(result.stdout)
            time.sleep(0.02)
        self.fail(f"daemon did not become ready: {result.stderr}")

    def test_owner_can_read_the_same_installation_after_restart(self):
        first = self.start_daemon()
        self.assertEqual(first["protocol_major"], 1)
        self.assertEqual(first["epoch"], 1)
        self.assertTrue(first["installation_id"])
        self.stop_daemon()
        self.assertEqual(first, self.start_daemon())

    def read(self, *args):
        result = self.cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def ask_command(self, installation, request_id, question):
        return (
            "ask", "--installation-id", installation["installation_id"],
            "--epoch", str(installation["epoch"]), "--request-id", request_id, question,
        )

    def ask(self, installation, request_id, question):
        return self.read(*self.ask_command(installation, request_id, question))

    def drop_response(self, path, body):
        payload = json.dumps(body).encode()
        headers = (
            f"POST {path} HTTP/1.1\r\n"
            "Host: localhost\r\nContent-Type: application/json\r\n"
            f"Connection: close\r\nContent-Length: {len(payload)}\r\n\r\n"
        ).encode()
        if self.split_uids:
            original_uid, original_gid = os.geteuid(), os.getegid()
            os.setegid(1)
            os.seteuid(self.owner_uid)
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(5)
                client.connect(str(self.socket))
                client.sendall(headers + payload)
                # Close without receiving the result.
        finally:
            if self.split_uids:
                os.seteuid(original_uid)
                os.setegid(original_gid)

    def publish_reply(self, text):
        staged = self.reply.with_suffix(".tmp")
        staged.write_text(text, encoding="utf-8")
        staged.chmod(0o644)
        staged.replace(self.reply)

    def wait_for_answer(self):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            snapshot = self.read("conversation")
            if snapshot["turns"][0]["state"] == "succeeded":
                return snapshot
            time.sleep(0.02)
        self.fail(f"scripted reply never completed: {snapshot}")

    def test_turn_finishes_after_asking_cli_exits_and_survives_restart(self):
        installation = self.start_daemon("--test-reply-file", str(self.reply))
        initial = self.read("conversation")
        self.assertEqual(initial["bot_name"], "Orchestrator")
        self.assertEqual(initial["turns"], [])
        self.assertEqual(self.read("tasks"), {"tasks": []})

        receipt = self.ask(installation, "ask-1", "Is the daemon running?")
        pending = self.read("conversation")["turns"][0]
        self.assertEqual(pending["state"], "running")
        self.assertEqual(pending["run_id"], receipt["run_id"])
        self.assertEqual(pending["turn_id"], receipt["turn_id"])
        self.assertEqual(self.read("tasks"), {"tasks": []})

        self.publish_reply("The daemon is running.")
        completed = self.wait_for_answer()
        self.assertEqual(completed["turns"][0]["reply"], "The daemon is running.")
        self.assertEqual(completed["turns"][0]["run_id"], receipt["run_id"])
        self.assertEqual(completed["turns"][0]["turn_id"], receipt["turn_id"])
        self.assertEqual(completed["bot_id"], initial["bot_id"])
        self.assertEqual(completed["conversation_id"], initial["conversation_id"])

        self.stop_daemon()
        self.assertEqual(self.start_daemon("--test-reply-file", str(self.reply)), installation)
        self.assertEqual(self.read("conversation"), completed)
        self.assertEqual(self.read("tasks"), {"tasks": []})

    def test_lost_response_lookup_and_replay_across_restart(self):
        installation = self.start_daemon("--test-reply-file", str(self.reply))
        self.drop_response(
            "/v1/owner/conversation/turns",
            dict(installation, request_id="lost-1", text="Show me what committed"),
        )
        receipt = self.read("receipt", "lost-1")
        self.publish_reply("One turn committed.")
        self.wait_for_answer()

        self.stop_daemon()
        self.start_daemon("--test-reply-file", str(self.reply))
        self.assertEqual(self.read("receipt", "lost-1"), receipt)
        self.assertEqual(self.ask(installation, "lost-1", "Show me what committed"), receipt)
        conflict = self.cli(*self.ask_command(installation, "lost-1", "Different question"))
        self.assertEqual(conflict.returncode, 1)
        self.assertEqual(json.loads(conflict.stderr), {"code": "request_id_conflict"})
        self.assertEqual(len(self.read("conversation")["turns"]), 1)

        audit = self.read("audit")
        accepted = [entry for entry in audit if entry["kind"] == "conversation.accepted"]
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0]["run_id"], receipt["run_id"])
        self.assertEqual(accepted[0]["actor"], "owner:local")
        self.assertNotIn("Show me what committed", json.dumps(audit))
        self.assertNotIn("One turn committed.", json.dumps(audit))
        self.assertEqual(self.read("tasks"), {"tasks": []})

    def test_restart_interrupts_a_turn_until_the_owner_explicitly_retries(self):
        installation = self.start_daemon("--test-reply-file", str(self.reply))
        original = self.ask(installation, "interrupted-1", "Try again after restart")
        self.stop_daemon()

        self.publish_reply("A fresh Run answered.")
        self.start_daemon("--test-reply-file", str(self.reply))
        interrupted = self.read("conversation")["turns"][0]
        self.assertEqual(interrupted["state"], "interrupted")
        self.assertEqual(interrupted["turn_id"], original["turn_id"])
        self.assertEqual(interrupted["run_id"], original["run_id"])
        self.assertEqual(interrupted["reply"], "")
        self.assertEqual(self.ask(installation, "interrupted-1", "Try again after restart"), original)
        self.assertEqual(self.read("conversation")["turns"][0], interrupted)

        retry = (
            "retry", "--installation-id", installation["installation_id"],
            "--epoch", str(installation["epoch"]), "--request-id", "retry-1",
            "--expected-run-id", original["run_id"], original["turn_id"],
        )
        replacement = self.read(*retry)
        self.assertEqual(replacement["turn_id"], original["turn_id"])
        self.assertNotEqual(replacement["run_id"], original["run_id"])
        self.assertEqual(self.read(*retry), replacement)
        completed = self.wait_for_answer()
        self.assertEqual(len(completed["turns"]), 1)
        self.assertEqual(completed["turns"][0]["reply"], "A fresh Run answered.")
        self.assertEqual(completed["turns"][0]["run_id"], replacement["run_id"])
        stale = self.cli(*(arg if arg != "retry-1" else "retry-2" for arg in retry))
        self.assertEqual(stale.returncode, 1)
        self.assertEqual(json.loads(stale.stderr), {"code": "stale_turn"})
        self.assertEqual(self.read("receipt", "interrupted-1"), original)
        self.assertEqual(self.read("tasks"), {"tasks": []})

    def test_second_writer_is_rejected_without_disturbing_the_first(self):
        first = self.start_daemon()
        duplicate = self.spawn_daemon()
        try:
            duplicate.communicate(timeout=5)
            self.assertNotEqual(duplicate.returncode, 0)
        finally:
            if duplicate.poll() is None:
                duplicate.kill()
                duplicate.communicate(timeout=5)
        self.assertEqual(self.read("status"), first)

    def test_kernel_peer_uid_controls_owner_access(self):
        if self.split_uids:
            self.start_daemon()
            denied = self.cli("status", uid=3)
        else:
            self.daemon = self.spawn_daemon(owner_uid=self.owner_uid + 1)
            deadline = time.monotonic() + 5
            while not self.socket.exists() and time.monotonic() < deadline:
                self.assertIsNone(self.daemon.poll())
                time.sleep(0.02)
            denied = self.cli("status")
        self.assertEqual(denied.returncode, 1)
        self.assertEqual(json.loads(denied.stderr), {"code": "denied"})
        self.assertEqual(denied.stdout, "")

    def test_command_preconditions_reject_wrong_installation_epoch_and_protocol(self):
        installation = self.start_daemon("--test-reply-file", str(self.reply))
        for field, value, expected in (
            ("installation_id", "another-installation", "stale_installation"),
            ("epoch", 2, "stale_installation"),
            ("protocol_major", 2, "incompatible_protocol"),
        ):
            with self.subTest(field=field):
                payload = dict(installation, request_id="bad-pin", text="Must not run")
                payload[field] = value
                result = subprocess.run(
                    [
                        "curl", "-q", "--silent", "--show-error", "--fail-with-body",
                        "--max-time", "5", "--noproxy", "*", "--unix-socket", str(self.socket),
                        "--header", "Content-Type: application/json", "--data-binary", "@-",
                        "http://localhost/v1/owner/conversation/turns",
                    ],
                    input=json.dumps(payload), text=True, capture_output=True, timeout=6,
                    **self.identity(self.owner_uid),
                )
                self.assertEqual(result.returncode, 22, result.stderr)
                self.assertEqual(json.loads(result.stdout), {"code": expected})
        self.assertEqual(self.read("conversation")["turns"], [])
        self.assertEqual(self.read("tasks"), {"tasks": []})


if __name__ == "__main__":
    unittest.main()
