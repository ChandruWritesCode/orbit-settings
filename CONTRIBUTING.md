# Contributing to Orbit

Start with the [installation prerequisites](README.md#install-on-fedora) and [configuration map](docs/ARCHITECTURE.md). Run the editor from source during development.

```bash
/usr/bin/python3 -B -m unittest discover -s tests
/usr/bin/python3 install.py --check
/usr/bin/python3 orbit.py --shell-only
```

The unit tests use a temporary home. The compatibility check reads your current desktop files. Run live reload, gesture, phone and display tests only in a suitable session. Report which integrations you actually tested.

## Changing a control

1. Trace the setting through reading, rendering and restoration. Keep unrelated fields intact, including unknown JSON properties. Test no-change round trips and invalid input.
2. Check both shell-only and full mode. Avoid enabling optional services on startup.
3. Update the relevant guide and run `python3 tools/reference.py` for field reference changes. Review the resulting diff.
4. For preset changes, hand-select portable values in `presets/chandru.json` and review [the exclusion list](docs/PRESET.md#boundaries). Never copy a home directory, account details, raw snapshots or arbitrary commands into the preset.

Run `python3 tools/package.py` to create the source ZIP and Python installer in the parent directory. Inspect the included files before distributing a build.

## Reporting issues

Include your desktop versions, configuration mode, steps, expected result and observed result. Redact personal paths, account names, network addresses and credentials. Include a minimal example instead of a complete shell configuration.
