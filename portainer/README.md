# Portainer

![Portainer](../screenshots/portainer.png)

Docker management UI (Community Edition).

**Local URL:** `http://<NAS_IP>:9000`
**External URL:** none. Away from home, turn on Tailscale and open the same Local URL.

## Setup

Upload via `deploy.sh` from your local machine and register the stack in Container Manager (see root README).

## Remote access

Portainer controls Docker on the whole NAS, so it is not published to the internet. The router forward for port 19000 was removed on 2026-12-26.

The NAS runs Tailscale as a subnet router for the home LAN, so a device signed in to the same tailnet reaches `http://<NAS_IP>:9000` from anywhere. Portainer serves plain HTTP; Tailscale encrypts the traffic outside the LAN.

- If the link stops working away from home, check that Tailscale is on, then that the NAS key has not expired (Tailscale admin console → Machines).
- Do not add the router forward back to get around a Tailscale problem. `docker` over SSH still works.

## Data

Container data is persisted in a named Docker volume `portainer_data`.

## Homepage Integration

The Homepage dashboard connects to Portainer via the `portainer` widget. Set `HOMEPAGE_VAR_PORTAINER_KEY` in root `.env` to an API key generated from **Account Settings → Access Tokens** in the Portainer UI.
