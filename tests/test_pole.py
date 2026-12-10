"""Unit tests for the PyPole Python API library."""

import unittest
from unittest.mock import patch
from pypole import PoleClient, Robot, Turtle, RobotState, TurtleState, PoleConnectionError, RobotCrashError
import pole  # compatibility alias test


class MockClient:
    def __init__(self):
        self.history = []
        self.next_response = None

    def send_command(self, payload):
        self.history.append(payload)
        if self.next_response:
            resp = self.next_response
            self.next_response = None
            return resp
        cmd = payload.get("cmd")
        if cmd == "move_up":
            return {"status": "ok", "x": 1, "y": 2, "is_painted": False, "crashed": False}
        elif cmd == "move_down":
            return {"status": "ok", "x": 1, "y": 1, "is_painted": False, "crashed": False}
        elif cmd == "move_left":
            return {"status": "ok", "x": 1, "y": 1, "is_painted": False, "crashed": False}
        elif cmd == "move_right":
            return {"status": "ok", "x": 2, "y": 1, "is_painted": False, "crashed": False}
        elif cmd == "paint":
            return {"status": "ok", "x": 2, "y": 1, "is_painted": True, "crashed": False}
        elif cmd == "turtle_forward":
            return {"status": "ok", "x": 50.0, "y": 0.0, "angle": 90.0, "pen": True}
        elif cmd == "turtle_left":
            return {"status": "ok", "x": 0.0, "y": 0.0, "angle": 180.0, "pen": True}
        return {"status": "ok", "x": 1, "y": 1, "is_painted": False, "crashed": False, "wall_up": False, "wall_right": False}


class TestPyPoleApi(unittest.TestCase):
    def test_package_aliases(self):
        self.assertIsNotNone(pole.Robot)
        self.assertIsNotNone(pole.Turtle)

    def test_robot_state_properties(self):
        st = RobotState({
            "status": "ok",
            "x": 4,
            "y": 5,
            "is_painted": True,
            "crashed": False,
            "wall_up": True,
            "wall_down": False,
            "wall_left": False,
            "wall_right": True
        })
        self.assertEqual(st.x, 4)
        self.assertEqual(st.y, 5)
        self.assertTrue(st.is_painted)
        self.assertTrue(st.закрашено)
        self.assertFalse(st.чисто)
        self.assertTrue(st.стена_сверху)
        self.assertTrue(st.сверху_стена)
        self.assertFalse(st.сверху_свободно)
        self.assertTrue(st.снизу_свободно)
        self.assertTrue(st.слева_свободно)
        self.assertFalse(st.справа_свободно)

    def test_robot_methods(self):
        client = MockClient()
        bot = Robot(client=client, verbose=False)

        bot.right()
        self.assertEqual(client.history[-1], {"cmd": "move_right"})

        bot.вправо()
        self.assertEqual(client.history[-1], {"cmd": "move_right"})

        bot.paint()
        self.assertEqual(client.history[-1], {"cmd": "paint"})

        bot.закрасить()
        self.assertEqual(client.history[-1], {"cmd": "paint"})

    def test_robot_crash_raises(self):
        client = MockClient()
        client.next_response = {
            "status": "crash",
            "x": 1,
            "y": 1,
            "crashed": True,
            "wall_up": True,
            "message": "Wall collision error!"
        }
        bot = Robot(client=client, verbose=False)
        with self.assertRaises(RobotCrashError) as ctx:
            bot.up()
        self.assertIn("Wall collision", str(ctx.exception))

    def test_turtle_methods(self):
        client = MockClient()
        turtle = Turtle(client=client, verbose=False)

        turtle.forward(50)
        self.assertEqual(client.history[-1], {"cmd": "turtle_forward", "dist": 50.0})

        turtle.вперёд(100)
        self.assertEqual(client.history[-1], {"cmd": "turtle_forward", "dist": 100.0})

        turtle.left(90)
        self.assertEqual(client.history[-1], {"cmd": "turtle_left", "angle": 90.0})

        turtle.опустить_хвост()
        self.assertEqual(client.history[-1], {"cmd": "turtle_pen_down"})

        turtle.поднять_хвост()
        self.assertEqual(client.history[-1], {"cmd": "turtle_pen_up"})

    def test_plugin_keybindings_client(self):
        sent = []

        def fake_send(payload):
            sent.append(payload)
            cmd = payload.get("cmd")
            if cmd == "list_keybindings":
                return {"status": "ok", "keybindings": [{"plugin_id": "demo", "spec": {"id": "k1"}}]}
            if cmd == "poll_keybinding_events":
                return {"status": "ok", "events": [{"plugin_id": "demo", "id": "k1", "shortcut": "Ctrl + Shift + P"}]}
            return {"status": "ok"}

        client = PoleClient(socket_path="/tmp/nonexistent.sock")
        with patch.object(client, "send_command", side_effect=fake_send):
            client.register_keybinding(
                "k1",
                "Ctrl+Shift+P",
                title="Demo Snippet",
                plugin_id="demo",
                snippet="вывод 42\n",
                python_snippet="print(42)\n",
            )
            self.assertEqual(sent[-1], {
                "cmd": "register_keybinding",
                "plugin_id": "demo",
                "id": "k1",
                "shortcut": "Ctrl+Shift+P",
                "emit_event": True,
                "title": "Demo Snippet",
                "snippet": "вывод 42\n",
                "python_snippet": "print(42)\n",
            })

            kbs = client.list_keybindings(plugin_id="demo")
            self.assertEqual(len(kbs), 1)
            events = client.poll_keybinding_events(plugin_id="demo")
            self.assertEqual(events[0]["id"], "k1")
            client.unregister_keybinding("k1", plugin_id="demo")
            self.assertEqual(sent[-1]["cmd"], "unregister_keybinding")
            client.clear_keybindings(plugin_id="demo")
            self.assertEqual(sent[-1]["cmd"], "clear_plugin_keybindings")


if __name__ == "__main__":
    unittest.main()
