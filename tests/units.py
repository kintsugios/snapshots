#!/usr/bin/python3
"""What needs no Btrfs: python3 tests/units.py"""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("snapshots", HERE + "/../src/kintsugios-snapshots")
snapshots = importlib.util.module_from_spec(importlib.util.spec_from_loader("snapshots", loader))
loader.exec_module(snapshots)

OLD = {"passwd": "root:x:0:0:root:/root:/bin/bash\ndaemon:x:1:1::/:/bin/false\nada:x:1000:1000:Ada:/home/ada:/bin/bash\n"
                 "gone:x:1001:1001::/home/gone:/bin/bash\nnobody:x:65534:65534::/:/bin/false\n",
       "shadow": "root:!:1::::::\ndaemon:*:1::::::\nada:OLD:1::::::\ngone:G:1::::::\nnobody:*:1::::::\n",
       "group": "root:x:0:\nsudo:x:27:ada,gone\naudio:x:29:pulse,gone\nlp:x:7:ada\nada:x:1000:\ngone:x:1001:\n",
       "gshadow": "root:*::\nsudo:*::ada,gone\naudio:*::pulse,gone\nlp:*::ada\nada:!::\ngone:!::\n",
       "subuid": "ada:100000:65536\ngone:165536:65536\n", "subgid": "ada:100000:65536\n"}
NOW = {"passwd": OLD["passwd"].replace("gone:x:1001:1001::/home/gone", "eve:x:1002:1002:Eve:/home/eve").replace("bash\neve", "zsh\neve")
                 + "new-daemon:x:130:130::/:/bin/false\n",
       "shadow": "root:ROOT:9::::::\ndaemon:*:1::::::\nada:NEW:9::::::\neve:E:9::::::\nnew-daemon:*:9::::::\n",
       "group": "root:x:0:\nsudo:x:27:eve\naudio:x:29:ada,pulse\nada:x:1000:\neve:x:1002:\nnew-daemon:x:130:\n",
       "gshadow": "root:*::\nsudo:*::eve\naudio:*::ada,pulse\nada:!::\neve:!::\nnew-daemon:!::\n",
       "subuid": "ada:100000:65536\neve:231072:65536\n", "subgid": "ada:100000:65536\neve:231072:65536\n"}


class Names(unittest.TestCase):
    def test_an_update_is_named_by_its_release_or_packages(self):
        self.assertEqual(snapshots.what([]), "")
        self.assertEqual(snapshots.what(["curl"]), "curl")
        self.assertEqual(snapshots.what(["curl", "a", "b"]), "curl + 2")
        self.assertEqual(snapshots.what(["curl", "KintsugiOS=27.1.0", "b"]), "KintsugiOS 27.1.0")


class Accounts(unittest.TestCase):
    def setUp(self):
        self.new = snapshots.merge_accounts(NOW, OLD)

    def names(self, name):
        return [r.split(":")[0] for r in self.new[name].splitlines()]

    def test_people_are_those_of_today(self):
        self.assertEqual(sorted(self.names("passwd")), ["ada", "daemon", "eve", "nobody", "root"])
        self.assertIn("ada:NEW:", self.new["shadow"])
        self.assertIn("root:ROOT:", self.new["shadow"])
        self.assertNotIn("gone", "".join(self.new.values()))

    def test_programs_are_those_of_the_snapshot(self):
        self.assertNotIn("new-daemon", "".join(self.new.values()))

    def test_groups(self):
        self.assertIn("sudo:x:27:eve\n", self.new["group"])
        self.assertIn("audio:x:29:pulse,ada\n", self.new["group"])
        self.assertIn("lp:x:7:ada\n", self.new["group"])        # not there today
        self.assertEqual(self.names("group"), self.names("gshadow"))

    def test_nothing_changes_without_a_change(self):
        same = snapshots.merge_accounts(OLD, OLD)
        for name in OLD:
            self.assertEqual(sorted(same[name].splitlines()), sorted(OLD[name].splitlines()))


class Hook(unittest.TestCase):
    """Which changes are a reason for a snapshot."""

    def changed(self, *lines):
        with open(HERE + "/../data/before-update", encoding="utf-8") as file:
            program = file.read().split("awk '")[1].split("')")[0]
        text = "VERSION 3\nAPT::Architecture=amd64\nDir::State=var/lib/apt/ x y z a b c d e f\n\n" + "\n".join(lines) + "\n"
        return subprocess.run(["awk", program], input=text, capture_output=True, text=True, check=True).stdout.split()

    def test_lines(self):
        self.assertEqual(self.changed(
            "zsh - - none < 5.9-8 amd64 none /var/cache/apt/archives/zsh.deb",
            "curl 8.1 amd64 none < 8.2 amd64 none /var/cache/apt/archives/curl.deb",
            "curl 8.1 amd64 none < 8.2 amd64 none **CONFIGURE**",
            "nano 7 amd64 none > - - none **REMOVE**"), ["curl", "nano"])
        self.assertEqual(self.changed("zsh - - none < 5.9-8 amd64 none /var/cache/apt/archives/zsh.deb"), [])


class Carry(unittest.TestCase):
    def test_files(self):
        with tempfile.TemporaryDirectory() as folder:
            now, old = folder + "/now", folder + "/old"
            for root, files in ((now, NOW), (old, OLD)):
                for path in ("etc/default/grub.d", "etc/kintsugios-encryption", "etc/NetworkManager/system-connections", "etc/netplan", "var/lib/bluetooth/AA"):
                    os.makedirs(root + "/" + path)
                for name, text in files.items():
                    snapshots.write(root + "/etc/" + name, text)
                snapshots.write(root + "/etc/fstab", root)
                snapshots.write(root + "/etc/crypttab", "same")
                snapshots.write(root + "/etc/default/grub.d/90-t2linux.cfg", root)
            snapshots.write(now + "/etc/default/grub.d/62-resume.cfg", "resume_offset=2")
            snapshots.write(old + "/etc/default/grub.d/61-resume.cfg", "resume_offset=1")
            snapshots.write(now + "/etc/NetworkManager/system-connections/home", "wifi")
            snapshots.write(now + "/etc/netplan/90-NM-1.yaml", "wifi")
            snapshots.write(now + "/var/lib/bluetooth/AA/mouse", "key")
            self.assertFalse(snapshots.carry(now, old))
            self.assertEqual(snapshots.read(old + "/etc/netplan/90-NM-1.yaml"), "wifi")
            self.assertEqual(snapshots.read(old + "/var/lib/bluetooth/AA/mouse"), "key")
            self.assertEqual(snapshots.read(old + "/etc/fstab"), now)
            self.assertEqual(snapshots.read(old + "/etc/NetworkManager/system-connections/home"), "wifi")
            self.assertEqual(sorted(os.listdir(old + "/etc/default/grub.d")), ["62-resume.cfg", "90-t2linux.cfg"])
            self.assertEqual(snapshots.read(old + "/etc/default/grub.d/90-t2linux.cfg"), old)
            snapshots.write(old + "/etc/kintsugios-encryption/automatic.key", "void")
            self.assertTrue(snapshots.carry(now, old))
            self.assertEqual(os.listdir(old + "/etc/kintsugios-encryption"), [])


class Timeshift(unittest.TestCase):
    def test_finds_the_system_in_the_snapshot(self):
        info = snapshots.json.loads(snapshots.timeshift_info("1-2", 'NAME="x"\nPRETTY_NAME="KintsugiOS 27"\n'))
        self.assertEqual(info["subvolumes"], {"@": ["@", "-1", "0", "0", "1-2"]})
        self.assertEqual(info["sys-distro"], "KintsugiOS 27")


if __name__ == "__main__":
    unittest.main()
