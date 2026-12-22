# Still Sane, Exile? – private 3D Arbiter build

Private. The Arbiter of Ash model, animations, textures and sounds here come from
Path of Exile 2's own game files and belong to Grinding Gear Games. Keep this
repository private and don't pass these files on.

- `source/`: SSE with the 3D card game and the boss of the day.
- `game-model/`: the finished model, moves and sounds that go into the app.
- `game-sounds/`, `game-files/`: the extracted originals. The large text dumps in
  `game-files/json` are left out (GitHub takes no file over 100 MB); GGPK Explorer makes them again.
- `game-tools/`, `extract-tools/`: the scripts that made them.
- `build.sh`: builds the app with the 3D Arbiter into `app/`.
