# Unattended APT upgrades

Schedules package upgrades and optional reboots on Debian 13 and Ubuntu
24.04/26.04. Requires systemd and ansible-core 2.14+.

```yaml
- hosts: unattended_upgrades
  become: true
  roles:
    - bestiancode.sysadmin.apt_upgrade_unattended
```

## Example inventory

Install updates daily at 02:00 and check whether a reboot is needed at 04:00.
Times use the host's local timezone. Append an explicit timezone such as
`Europe/Berlin` to keep hosts in different timezones on one schedule.

```yaml
unattended_upgrades_on_calendar: "*-*-* 02:00:00"
unattended_upgrades_randomized_delay: "0s"
unattended_upgrades_excluded_packages:
  - check-mk-*
unattended_upgrades_excluded_services:
  - omd.service
  - app@*.service
unattended_upgrades_reboot_enabled: true
unattended_upgrades_reboot_on_calendar: "*-*-* 04:00:00"
```

Both exclusion lists accept `*` and `?`. Package exclusions apply to unattended
upgrades. Service exclusions apply to `needrestart`, which also runs during
manual APT operations. Package scripts and full reboots can still restart
excluded services.

## Defaults

- **Schedule.** Upgrades start on weekdays at 06:00 with up to 30 minutes of random
  delay. Hosts with an odd number at the end of their short inventory name run on
  odd dates. Other hosts run on even dates. Set
  `unattended_upgrades_fixed_random_delay: true` for a stable delay per host.
  APT refreshes its package lists separately at 05:00 with up to 30 minutes of
  delay. Timers skip slots missed while they were stopped.
- **Reboots.** Opt in with `unattended_upgrades_reboot_enabled: true`. The timer
  checks for `/run/reboot-required` or a pending kernel update from `needrestart`.
  If APT or dpkg is busy, the next check runs at the next scheduled time.
  Set `unattended_upgrades_reboot_randomized_delay` to spread checks across a
  window. For redundant hosts, use separate windows and set
  `unattended_upgrades_reboot_peer` to a mapping with the peer's `host` and a
  TCP `port` or a list of TCP `ports`. The host skips its reboot window if any
  configured port is unreachable. Set `unattended_upgrades_reboot_check` to an
  absolute path to a root-managed executable for application checks. The role
  runs it only when a reboot is needed and the package manager is idle. A failed
  check or one that exceeds 100 seconds skips the reboot window.
- **Package sources.** Updates can come from any configured APT origin. Use
  `unattended_upgrades_origins_patterns` to narrow the list. For Debian security
  updates only, use `['origin=Debian,codename=${distro_codename}-security']`.
- **Configuration and cleanup.** APT keeps locally modified dpkg configuration
  files on conflicts, including during manual upgrades. Unattended upgrades
  remove unused kernels and dependencies. Set
  `unattended_upgrades_remove_unused_dependencies: false` to keep dependencies
  that were already unused before the run.

Set `unattended_upgrades_enabled: false` to turn off unattended installations
and scheduled reboots while keeping APT metadata refreshes enabled.

## Slack notification before reboot

With automatic reboots enabled, set `unattended_upgrades_reboot_slack_webhook`
to a [Slack Incoming Webhook URL](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/)
or a [Workflow Builder webhook URL](https://slack.com/help/articles/360041352714).
For Workflow Builder, define a text variable named `text` and use it in the
Send a message step. Store the URL in Ansible Vault.

```yaml
unattended_upgrades_reboot_slack_webhook: "{{ vault_unattended_upgrades_reboot_slack_webhook }}"
unattended_upgrades_reboot_slack_delay_minutes: 5
```

When a reboot is needed and all checks pass, the service sends the hostname and
planned UTC time to Slack. After the five-minute warning period by default, it
checks APT, the reboot requirement and configured health checks again. A failed
check skips the reboot. A Slack delivery failure does not block the reboot.
With an empty webhook, the service reboots as soon as the checks pass.

## Verify on the host

```bash
systemctl list-timers --all 'apt-daily*' 'bestiancode-unattended-reboot*'
sudo unattended-upgrade --dry-run --debug
journalctl -u apt-daily-upgrade.service -u bestiancode-unattended-reboot.service
```

The role writes `/etc/apt/apt.conf.d/52unattended-upgrades-sysadmin` and
`/etc/needrestart/conf.d/bestiancode-unattended-upgrades.conf`.
