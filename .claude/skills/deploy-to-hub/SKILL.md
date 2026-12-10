---
name: deploy-to-hub
description: Copy the app and the guest gateway onto a Home Assistant hub. Use only when the user asks to deploy or install to a hub.
disable-model-invocation: true
argument-hint: "[hub address or mounted config path]"
---

# Deploy to a Home Assistant hub

Target: `$ARGUMENTS`. This is either a path where the hub's `/config` folder is mounted (Samba share,
for example `/Volumes/config`) or an SSH address such as `root@homeassistant.local`. If it is empty, ask.

Do these in order and stop at the first failure.

1. **Tests.** Run `python3 -m pytest hub/tests -q`. Do not deploy if anything fails.
2. **Translations.** Run `node .claude/skills/i18n-check/check_i18n.js`. Report gaps; ask before deploying with gaps.
3. **Cache version.** If any file in the `SHELL` list of `sw.js` changed since the last deploy
   (`git diff --name-only <last deploy tag>..HEAD`, tags are named `deploy-YYYYMMDD-N`) and the
   `CACHE` name in `sw.js` did not change, bump it by one (`shc-v3` to `shc-v4`) and commit that.
4. **Show the plan.** List exactly what will be copied where, and wait for the user's yes:
   - app files (`index.html`, `guest.html`, `sw.js`, `manifest.webmanifest`, `qrcode.js`, `*.png`) to `<config>/www/shc/`
   - `hub/custom_components/shc/` to `<config>/custom_components/shc/`
   Never copy `hub/dev_server.py`, `hub/tests/`, `.claude/` or `.git/`.
5. **Copy.** Mounted path: `rsync -av`. SSH: `rsync -av -e ssh` or `scp -r`. Do not use `--delete`.
6. **configuration.yaml.** Check that it has a top-level `shc:` line. If not, show the line to add
   (see the docstring at the top of `hub/custom_components/shc/__init__.py`) and ask before editing it.
7. **Restart.** A changed custom component needs a Home Assistant restart. Tell the user; restart only if they say so.
   App-only changes need no restart.
8. **Verify.** Open `http://<hub>:8123/local/shc/index.html` and `http://<hub>:8123/api/shc/guest/hello` if reachable.
   If `guest_port` is set under `shc:`, also check `http://<hub>:<guest_port>/` shows the guest page and
   `http://<hub>:<guest_port>/index.html` says "Not found".
   Then tag the commit `deploy-YYYYMMDD-N`.

Never print, log or commit a Home Assistant access token, a guest door code, a tunnel token or a link key.
