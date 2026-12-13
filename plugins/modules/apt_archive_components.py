#!/usr/bin/python
# Copyright: (c) 2026, BestianCode
# BSD-2-Clause
"""Enable a component in the distribution archives already used by APT."""

from pathlib import Path
import re

from ansible.module_utils.basic import AnsibleModule


def index_fields(output):
    for paragraph in output.split("\n\n"):
        yield dict(line.split(": ", 1) for line in paragraph.splitlines()
                   if ": " in line and not line.startswith((" ", "\t")))


def archive_targets(module, configured_only=False):
    _, arch, _ = module.run_command(["dpkg", "--print-architecture"], check_rc=True)
    command = ["apt-get", "indextargets"]
    if configured_only:
        command.append("--no-release-info")
    command += ["Identifier: Packages", f"Architecture: {arch.strip()}"]
    _, output, _ = module.run_command(command, check_rc=True)
    return list(index_fields(output))


def add_component_line(line, component):
    match = re.fullmatch(r"(\s*deb\s+(?:\[[^\]]+\]\s+)?\S+\s+\S+)([^#\r\n]*)(.*)", line)
    if not match:
        raise ValueError("APT source line no longer matches an active binary entry")
    prefix, components, comment = match.groups()
    if component in components.split():
        return line
    trimmed = components.rstrip()
    return prefix + trimmed + " " + component + components[len(trimmed):] + comment


def add_component_stanza(stanza, component):
    match = re.search(r"^Components:[^\r\n]*(?:\r?\n[ \t]+[^\r\n]*)*", stanza, re.I | re.M)
    if not match:
        raise ValueError("APT source stanza no longer has a Components field")
    if component in match.group().split(":", 1)[1].split():
        return stanza
    return stanza[:match.end()] + " " + component + stanza[match.end():]


def update_text(path, contents, entries, component):
    if path.suffix == ".sources":
        # APT counts actual deb822 stanzas, excluding comment-only paragraphs.
        stanzas = re.split(r"(\r?\n(?:[ \t]*\r?\n)+)", contents)
        active = [i for i in range(0, len(stanzas), 2)
                  if re.search(r"^Types:", stanzas[i], re.I | re.M)]
        for entry in entries:
            index = active[entry - 1]
            stanzas[index] = add_component_stanza(stanzas[index], component)
        return "".join(stanzas)

    lines = contents.splitlines(keepends=True)
    for entry in entries:
        line = lines[entry - 1]
        stripped = line.rstrip("\r\n")
        lines[entry - 1] = add_component_line(stripped, component) + line[len(stripped):]
    return "".join(lines)


def component_updates(targets, configured, origin, release, component):
    codenames = {release, release + "-updates", release + "-security"}
    candidates = {}
    # Some suites publish no packages for an enabled component. APT omits
    # their empty indexes unless --no-release-info is used.
    seen = {(target.get("Repo-URI"), target.get("Release")) for target in configured
            if target.get("Component") == component}
    for target in targets:
        if target.get("Origin") != origin or target.get("Trusted") != "yes":
            continue
        if target.get("Codename") not in codenames:
            continue
        if origin == "Ubuntu" and target.get("Suite") not in codenames:
            continue
        if target.get("Component") == "main":
            entry = target.get("Sourcesentry", "")
            repo = (target.get("Repo-URI"), target.get("Release"))
            candidates.setdefault(entry, set()).add(repo)

    if not candidates:
        raise ValueError(f"No trusted {origin} main indexes for {release}; check apt update")

    updates = {}
    for entry, repos in candidates.items():
        missing = repos - seen
        if not missing:
            continue
        if missing != repos:
            raise ValueError("The component is already present for only some suites in an APT source stanza. "
                             "Split the stanza or enable the component in the remaining suites.")
        # A deb822 Components field applies to every URI and suite in the stanza.
        # Avoid extending a stanza that mixes distribution and third-party indexes.
        if any(t.get("Sourcesentry") == entry and t.get("Component") == "main"
               and (t.get("Trusted") != "yes"
                    or t.get("Origin") not in {origin, origin + " Backports"})
               for t in targets):
            raise ValueError("An APT source stanza mixes distribution and other indexes")
        filename, number = entry.rsplit(":", 1)
        updates.setdefault(Path(filename).resolve(), set()).add(int(number))
    return updates


def main():
    module = AnsibleModule(
        argument_spec=dict(
            distribution=dict(type="str", required=True, choices=["Debian", "Ubuntu"]),
            release=dict(type="str", required=True),
            enable_component=dict(type="bool", default=False),
            enable_backports=dict(type="bool", default=False),
        ),
        supports_check_mode=True,
    )
    origin, release = (module.params[k] for k in ("distribution", "release"))
    targets = archive_targets(module)
    suites = (release + "-backports", "stable-backports", "oldstable-backports")
    backports = any(
        t.get("Trusted") == "yes" and t.get("Component") == "main"
        and t.get("Release") in suites
        and ((origin == "Debian" and t.get("Origin") == "Debian Backports"
              and t.get("Codename") == release + "-backports")
             or (origin == "Ubuntu" and t.get("Origin") == "Ubuntu"
                 and t.get("Suite") == release + "-backports"))
        for t in targets
    )

    configured = archive_targets(module, configured_only=True) if (
        module.params["enable_component"] or not backports
    ) else []
    if module.params["enable_backports"] and not backports:
        configured_backports = any(t.get("Release") in suites and t.get("Component") == "main"
                                   for t in configured)
        if configured_backports and not module.check_mode:
            module.fail_json(msg=f"{release}-backports/main is configured but APT has no trusted "
                                 "official package index for it. Check the existing source and mirror.")

    edits = {}
    backups = []
    if module.params["enable_component"]:
        component = "contrib" if origin == "Debian" else "universe"
        try:
            for path, entries in component_updates(targets, configured, origin, release, component).items():
                with path.open(encoding="utf-8", newline="") as stream:
                    original = stream.read()
                updated = update_text(path, original, entries, component)
                if updated != original:
                    edits[path] = updated
        except (ValueError, OSError, IndexError):
            module.fail_json(msg=f"Cannot enable {component} in active {origin} sources. "
                             "Check for missing indexes or a stanza with mixed component coverage.")

    if not module.check_mode:
        for path, contents in edits.items():
            backups.append(module.backup_local(str(path)))
            temp = Path(module.tmpdir) / "apt-source"
            with temp.open("w", encoding="utf-8", newline="") as stream:
                stream.write(contents)
            module.atomic_move(str(temp), str(path))

    module.exit_json(changed=bool(edits), backups=backups, backports_enabled=backports)


if __name__ == "__main__":
    main()
