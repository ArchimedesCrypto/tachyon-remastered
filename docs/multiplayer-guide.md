# Tachyon multiplayer flight guide

For a game with friends, use **room codes**. Everyone needs the multiplayer build and the same signaling server address. The companion tries a direct connection first and falls back to the server’s UDP relay. Players normally need **no port forwarding**. If you already have a reachable host or play on a LAN, choose **Direct IP** to skip the server entirely.

## First flight

Close Tachyon. Run these commands from the repository root using Python 3.11 or newer. On Linux use `python3` if needed. The desktop app uses Tk. The command line works without Tk.

```sh
python -m tools.multiplayer
```

Open **Setup / Diagnostics**. Choose the folder containing `space.exe` if Steam detection missed it. Check the player name and press **Refresh**. The checks look for the remaster’s `Glide2x.dll`, the multiplayer `Netsock.dll` proxy, the optional NovaWorld `Ibrowse.dll` proxy and the settings `HW_TYPE=1` and `PORT=2766` in `Tachyon.cfg`. Refresh also checks 32-bit DirectPlay on Windows and reports firewall rules. These checks leave your installation alone.

If either proxy is missing, use a remaster package that includes multiplayer. To build one on Windows, follow [Customize a private package](../README_DEV.md#customize-a-private-package). The command `python -m tools.multiplayer.stage "$variant"` adds both DLLs to the package before you generate its checksums. Stage outside the game folder.

Close the game and companion, then [install and verify](../README.md#install-and-play-in-three-steps). The installer saves the original DLLs and any existing `LabMultiplayer.ini` in `tachyon-remastered.original/`. Disable or uninstall restores those files byte for byte and removes a session INI if none existed before installation. Leave the backup folder in place while playing.

**Choose a server before using codes.** Ask the organizer for the community server’s HTTPS address or run your own using the instructions below. The default `http://127.0.0.1:8766` reaches only your own machine. The setup button **Start Local Signaling Server** is for same-machine testing. For two PCs use the LAN command below.

## Host in three steps

1. Open **Host**. Enter the shared signaling address, room name, **Base Wars** or **Arena Match**, and a limit of 2–32 players. Leave **Direct IP host** off. Enable **Public listing** only if anyone browsing the server may join.
2. Click **Start Hosting**. Use **Copy Code** to send the displayed code, for example `BORA-7492`, to friends along with the server address.
3. Click **Launch Tachyon**, open **Multiplayer → TCPIP** and create a game with the same mode and limit. Keep the companion running. The peer table shows virtual addresses, transport and measured ping.

## Join in three steps

1. In **Join**, paste the shared signaling address and room code. Leave the Direct IP toggle off.
2. Click **Connect**. Wait for **P2P Direct** or **Relayed**. Either works. The ping is the measured round trip to the host.
3. Click **Launch Tachyon**, then **Multiplayer → TCPIP → Join → Sessions Found**. Select the host. If the list is empty, make sure the host has created the in-game session.

Exit Tachyon before switching sessions. Click **Stop Hosting** or **Disconnect**, or close the companion. This shuts down the bridge and resets `LabMultiplayer.ini` to `mode=off`. After a forced shutdown, close the game and remove the stale INI before playing offline.

## Direct IP and Auto-UPnP

On **Host**, select **Direct IP host** and leave **Public listing** off. Start hosting and create the TCPIP game as above. On a LAN, share the host’s LAN address with UDP port 2766, for example `192.168.1.20:2766`. On **Join**, tick **Direct IP:Port**, enter that address and click **Connect**. Launch and join through **Sessions Found**. The Direct IP badge means the address is configured. The game confirms reachability.

For Internet play the host needs a reachable public IPv4 address. **Auto-UPnP** asks a compatible router to map UDP 2766 for the session. Stop normally to release the mapping. If unavailable, forward UDP 2766 to the host PC manually and share the public address. Remove the forward when done. If your ISP uses carrier-grade NAT, use a room code and relay instead.

On Windows, **Firewall helper** shows commands to review and copy into administrator PowerShell. The rules allow inbound and outbound UDP local port 2766 for the selected `space.exe` on Private networks. The helper never changes policy itself. The check reports matching rules, not a connectivity test. In bridge mode Python owns the network socket, so check Python’s private-network permission too. Keep loopback bridge port 27660 and the browser private.

## NovaWorld community browser

1. On **Setup / Diagnostics**, enter the community signaling address and click **Start NovaWorld browser** before starting the game.
2. Launch Tachyon from the **Join** tab. Open **Multiplayer → NovaWorld**. The Ibrowse proxy directs the game to `http://127.0.0.1:8767/novaworld`. You can also open that address locally to check the listing.
3. Click **Refresh**, select **JOIN** beside a public room, then leave NovaWorld and use **TCPIP → Join → Sessions Found**. Wait for the companion to confirm the route. Disconnect before choosing another room.

## Linux and Steam Proton

Run the companion with native Linux Python. Install your distribution’s Tk package, such as `python3-tk` on Debian or Ubuntu, for the GUI. Use Steam’s **Browse local files** to find the game. Put the same x86 Windows proxies and original DLLs there, checking capitalization and avoiding duplicate files differing only in case.

Enable Proton in Steam’s game compatibility settings. If Wine selects a built-in DLL, add `WINEDLLOVERRIDES="netsock,ibrowse,glide2x=n,b" %command%` to Steam launch options, preserving any existing options. Start the companion first. **Launch Tachyon** asks Steam to start app 32760. With Flatpak Steam or a custom shortcut, launch the matching installation manually through Steam after connecting.

## Terminal shortcuts

Set `TACHYON_DIR` to the game folder or append `--game-dir "path/to/game"` to a player command. Replace example addresses and codes. Launch the game separately and keep the terminal open until you exit the game. Press **Ctrl+C** to disconnect.

```sh
python -m tools.multiplayer --headless
python -m tools.multiplayer status
python -m tools.multiplayer host --name "Bora patrol" --mode basewars --max-players 16 --signaling https://rooms.example.org --public
python -m tools.multiplayer join BORA-7492 --signaling https://rooms.example.org
python -m tools.multiplayer host --direct --upnp
python -m tools.multiplayer direct 192.168.1.20:2766
```

## Run a signaling and relay server

The open-source server needs Python and the multiplayer modules. It needs no game files. One process holds the rooms in memory. Restarting it clears the list. For a LAN or VPS run this from the repository root.

```sh
python -m tools.multiplayer server --host 0.0.0.0 --port 8766 --relay-port 8767
```

Share the machine’s reachable address, for example `http://192.168.1.20:8766` on a trusted LAN. Test `/health` on that address. Both TCP 8766 for signaling and UDP 8767 for relay must reach the same process. The local browser uses TCP 8767 and can coexist with the UDP relay.

**Docker** from the repository root, using a shell with `&&` support

```sh
docker build -f tools/multiplayer/deploy/Dockerfile -t tachyon-relay . && docker run --rm -p 8766:8766/tcp -p 8767:8767/udp tachyon-relay
```

**Fly.io** with an authenticated Fly CLI and an existing app. Replace `APP` with your app name. Allocate a dedicated IPv4 with `fly ips allocate-v4 -a APP` once for UDP. Check hosting and address costs first. Deploy a single Machine.

```sh
fly deploy -a APP -c tools/multiplayer/deploy/fly.toml --ha=false
```

Share `https://APP.fly.dev`. On your own Internet server, put signaling behind HTTPS, restrict direct access to the HTTP backend, and route UDP 8767 to the same host. Avoid logging query strings containing session tokens. A relay can consume bandwidth. Monitor usage and limit access to your group as needed.

**Privacy.** Public listings expose the room name and code. Unlisted codes are invitations that can be guessed or shared. Use a game password if available. Peers and operators can learn network addresses. Game traffic is not encrypted. Use a nickname, a trusted server and trusted peers.
