![Datoso](https://github.com/laromicas/datoso/blob/master/bearlogo.png?raw=true)

# Datoso Seed Pleasuredome

[Datoso](https://github.com/laromicas/datoso) is a Python command line tool that downloads DAT files and organizes
them into a [ROMVault](https://www.romvault.com/)-compatible DatRoot.
This seed adds the [PleasureDome](https://pleasuredome.github.io/pleasuredome/) DAT sets.

## What it fetches

The sets published on pleasuredome.github.io, picked with `-do/--download` (config `PLEASUREDOME.download`, default
`mame,hbmame,fruitmachines`):

| Set | DatRoot |
|---|---|
| `mame` | `Arcade/MAME/…` (ROMs, CHDs, Software Lists, EXTRAs) |
| `mame_reference` | `Arcade/MAME Reference Sets/<version>/…`: old MAME versions that other emulators use (0.37b5, 0.78, 0.94, 0.106, 0.139, 0.160, 0.174) |
| `hbmame` | `Arcade/HBMAME/…` |
| `fruitmachines` | fruit machines (XML and ClrMamePro DATs) |
| `demul`, `pinmame`, `raine`, `kawaks` | `Arcade/Demul/…`, `Arcade/PinMAME/…`, `Arcade/Raine/…`, `Arcade/Kawaks/…` |
| `pinball` | Future Pinball / Visual Pinball |
| `fbneo` | `Emulators/FinalBurnNeo/roms/<system>`, the same folders as the fbneo seed |

**FinalBurn Neo:** `--fbneo-set release` (default) or `debug` picks the release DATs or the newer debug build's. If
you also use [datoso_seed_fbneo](https://github.com/laromicas/datoso_seed_fbneo), enable only one source; from most to
least complete: the FBNeo emulator (`datoso fbneo --source finalburnneo`), libretro (`--source libretro`), pleasuredome.

## Installation

Requires Python 3.11+. Use pip (a virtual environment is recommended):

```bash
pip install datoso-seed-pleasuredome
pip install "datoso[pleasuredome]"   # same, through datoso's extras
```

## Usage

```bash
datoso pleasuredome --fetch --process            # or -f -p
datoso pleasuredome -f -p -do mame,demul,pinmame  # pick the sets for this run
datoso pleasuredome -h                           # every option
```

A set that is not chosen is not downloaded or processed; its old DATs stay.
Options apply to that run; `-do all` takes every set. Make one permanent with e.g. `datoso config --set PLEASUREDOME.download mame,demul`.
See [Datoso](https://github.com/laromicas/datoso) for configuration and the other commands.

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.
Please make sure to update tests as appropriate.

## License

[MIT](https://choosealicense.com/licenses/mit/)
