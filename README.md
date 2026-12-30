# kintsugios-snapshots

Hält die Kernel im Gleichschritt mit den Btrfs-Snapshots von Timeshift.

Ein verschlüsseltes System hat `/boot` auf einer eigenen Partition, die in den Snapshots des Systems
fehlt. Nach dem Zurückgehen auf einen Snapshot könnten den Kerneln in `/boot` die Module fehlen. Deshalb
legt [`kintsugios-snapshot-boot`](data/kintsugios-snapshot-boot) in jeden Snapshot eine Kopie von `/boot`
und stellt sie mit ihm wieder her. Timeshift ruft es über `/etc/timeshift/backup-hooks.d` und
`restore-hooks.d` auf.

Ohne eigenes `/boot` oder mit rsync-Snapshots tut das Paket nichts.

Eingeschaltet wird Timeshift nicht hier, sondern vom Installer
([iso-builder](https://github.com/kintsugios/iso-builder), `files/btrfs/40-btrfs`).

## Bauen

```sh
tools/build-deb.sh          # nach build/
```
