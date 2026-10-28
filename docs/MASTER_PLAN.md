# Reelio — Master Plan

Author: Mahmood Hasan
Started: 2026-10-27
Status: v1.0 in development

## What Reelio Is
Windows desktop download manager. Fast, বাংলা-friendly, one-time license.
Downloads from YouTube, Facebook, TikTok, Udemy, Skillshare, file hosts, torrents.
No DRM bypass. No subscription. No server dependency for core features.

## Licensing Model
- One-time purchase, 1 year validity
- Offline Ed25519 signed key (no server required)
- 3 devices per license
- Payment: bKash / Nagad / Bank (manual)
- Later: Gumroad / Lemon Squeezy for international
- Renewal: 50% of original price

## Constraints (never violate)
1. No DRM bypass (Widevine, PlayReady, FairPlay — NOT supported)
2. No own VPN service
3. No own torrent index
4. No selling user data
5. No model training on user content without consent
6. No malware or adware bundling
7. Private license key never distributed

## Architecture

### Layer 0 — Foundation
Engine A: multi-thread HTTP download (Python httpx)
Engine B: yt-dlp wrapper for media sites
Shared: SQLite queue, JSON RPC, browser extension bridge, ffmpeg post-processor
URL router: auto-select A or B per URL pattern

### Layer 1 — 63 Core Features (v1.0-v2.0)

1. Fast Download (6): multi-segment, pause/resume/stop, reconnect, dead-link refresh, speed limit, per-site settings
2. Video & Music (6): YouTube/FB/IG/TikTok/Vimeo/X, quality preview, max quality, MP3+thumbnail, MP3/3GP/MP4 convert, live/streaming
3. Browser Extension (8): Chrome/Edge/Firefox, Download This Media button, arrow+enter select, right-click capture, Alt+click, browser→app forward, magnet/torrent/FTP, fallback
4. Torrent (6): any site, built-in search, speed indicator, filter junk, multi-select, auto-stop
5. Batch/Playlist (4): bulk paste, full playlist, skip downloaded, skip private
6. Site Grabber (5): scan page, detect types, filter, hide small, batch select
7. Download Management (7): auto-folder, status tabs, duplicate warn, drag-move, 1-10 concurrent, scheduler, analytics
8. Smart Tools (6): integrity check, resume incomplete, stuck recovery, clipboard detect, bad-link warn, error explanation
9. Security & Privacy (4): credential encryption, update verify, data protection, Windows Defender scan
10. Proxy Support (3): easy setup, per-site bypass, test button
11. UI (6): 4 themes, 3 languages (EN/BN/HI), taskbar progress, background, auto-start, silent mode
12. Update (2): new version notification, site-change extractor update

### Layer 2 — Advanced User-Facing (v1.5-v2.0)
HTTP/3 QUIC, WebDAV, S3, GDrive/Dropbox, HLS/DASH resume, subtitle+multi-audio, RSS auto-download, watch folder, CLI+JSON API+RPC, webhook, SHA-256/par2, archive extract, hash dedup, regex categorize, media index, encrypted history, VPN kill-switch, .onion resolve, VirusTotal hash, signed+delta update, ratio management, DHT/PEX/LSD, MSE/PE, uTP, tracker UI, IP blocklist, sequential, web seed, tray mini, global hotkeys, sparkline, priority drag, AMOLED, RTL, portable, multi-window, a11y, SMB/NFS, SSD write-spread, Linux/macOS/ARM64, Docker headless, family license, offline activation

### Layer 3 — Architectural (year 1-2)
Whisper transcript, scene detection, CLIP auto-tag, pHash dedup, EBU R128, multi-node fetch, LAN peer assist, CDN mirror racing, sneakernet, CAS store, ZFS/btrfs, tiered storage, Reed-Solomon, age/gpg, connection racing, BBR pacing, captive portal auto-reauth, sticky routing, JA3/JA4 rotation, DoH/DoT/DoQ, Tor arti, obfs4/Snowflake, cert pinning, Playwright fallback, DOM-diff auto-heal, WASM sandbox, signed plugin marketplace, declarative watch rules, local LLM planner, cost/bandwidth agent, NL library query, OpenTelemetry, canary/beta/stable, E2E settings sync (CRDT), queue migration, self-hosted sync, RPi/Termux/NAS/OpenWrt, provenance ledger, audit export, legal-hold, retention engine, NVENC/QSV/VAAPI, NPU, SmartNIC, WoL, shared queue server, RBAC/quota/SSO, WebRTC P2P CDN, IPFS/Filecoin, Nostr/Bluesky, blockchain attestation, Kyber hybrid

### Layer 4A — Frontier PoC (year 1-2)
Lightning nanopayment, Nostr relay discovery, C2PA content credentials, TEE (SGX/SEV), WebRTC P2P fetch, local multi-modal agent, Whisper transcript

### Layer 4B — Research (year 3-5)
CCNx/NDN, DTN Bundle, FHE search, neural codec, mesh radio, interplanetary DTN, eye-tracking/BCI, ambient computing, AR overlay, voice-native, swarm intelligence, ant-colony routing, immune defense, epigenetic config, slime-mold mirror, time-locked release, dead-man switch, temporal versioning, predictive prefetch

### Layer 5 — Intelligence & Process (year 1-2)
Source reputation, price tracker, regional map, legal check, alternative source, completeness check, version diff, shared playlists, annotation, collective tagging, request board, curated collections, federated communities, trust propagation, auto-chapter, knowledge graph, Q&A, highlight reel, cross-reference, flashcard, course→textbook, format migration, codec preservation, metadata archaeology, link rot fix, domain migration, versioned preservation, context-aware, source explanation, block reason, hash-chained log, counterfactual, audit hook, regression suite, self-diagnostics, auto-repair, degraded mode, graceful shutdown, auto-recovery, health telemetry, self-update+rollback, IDM/JDownloader/aria2 import-export, Dropbox/GDrive/Nextcloud, Plex/Jellyfin/Emby, qBittorrent/Transmission, bookmark sync, password manager, 20+ languages, cultural metadata, RTL, vertical script, sign language, audio description, content warning, post-quantum, ZK attestation, TPM/Secure Enclave, reproducible builds, SLSA L4, binary transparency, air-gapped, migration wizard, legacy import, gradual adoption, side-by-side, export everything, standard formats, API on all, plugin on all, theme engine, Lua/Python scripting, headless/TUI/Web UI, carbon-aware, efficiency metrics, hardware lifecycle, e-waste reduction, offset integration, offline-first, local-first, CRDT, split-brain, eventual consistency, backup automation, restore from scratch

### Layer 5+ — Philosophy (year 2+)
1. What Reelio is NOT
2. Who it is for
3. How open (code, data, protocol, API)
4. Who governs
5. Ethical ceiling
6. Legal jurisdiction
7. When does it end

## v1.0 Roadmap (Weeks 1-9)
Week 1: Engine A + Queue + tests — DONE
Week 2: Engine B (media.py) — IN PROGRESS
Week 3: License system (Ed25519)
Week 4: UI + Extension
Week 5: Installer
Week 6-7: Beta + Website
Week 8: Launch prep
Week 9: LAUNCH

## v1.1 (Weeks 10-12)
yt-dlp auto-update, torrent basic, auto-folder, batch download, playlist, subtitle, email templates, changelog

## v1.2 (Weeks 13-16)
Host plugins, site grabber, scheduler, proxy, analytics dashboard, Hindi UI, Glass theme, Gumroad integration

## v1.5 (Months 5-6)
macOS build, Linux build, settings sync, multi-window, advanced torrent, webhook, CLI mode, code signing cert

## v2.0 (Months 7-12)
Playwright fallback, HLS/DASH resume, local RPC API, scripting, DRM detection, 20+ languages, auto-updater, portable mode, family license, offline activation

## Tech Stack
Language: Python 3.14
UI: PySide6 6.12
HTTP: httpx 0.27
Media: yt-dlp 2026.10
Crypto: cryptography 43.0
Database: SQLite (stdlib)
Packager: PyInstaller + Inno Setup
License: Ed25519 offline signing

## Distribution
Website: GitHub Pages (free) → domain later ($10/year)
Downloads: GitHub Releases
Payment: bKash/Nagad/Bank manual → Gumroad later
Extension: Edge Add-ons, Firefox AMO, self-host fallback
Update: In-app auto-update (signed)

## Team
Solo (Mahmood Hasan) + AI assistant (OpenCode)
Future: Core (Layer 0-2), Advanced (Layer 3-4A), Research (Layer 4B), UX (Layer 5+)

## Cost
Dev setup: $0
Domain: $10/year (Month 3)
Code signing: $100-200/year (Month 6)
Business registration: 3000 BDT (Year 1)
Gumroad: 5% per sale (optional)

## Risks
Extractors break: Certain — yt-dlp auto-update
Key piracy: High — accept 5-10% loss
Chrome takedown: High — Edge + Firefox + fallback
Manual scale break: At 100+ sales — Gumroad
SmartScreen warning: Initial — code signing
Bank questions: Year 1 — business registration
Support load: 100+ customer — FAQ + templates
Solo burnout: Medium — weekly target

## Rules (never break)
1. One big feature per release.
2. Beta test before every release.
3. User feedback > own preference.
4. Never cross DRM boundary.
5. Never distribute private key.
6. Shipped > perfect.

## DRM Boundary
SUPPORTED: YouTube, FB, IG, TikTok, Vimeo, X, Udemy (most), Skillshare, Teachable, Thinkific, Podia, Kajabi, Gumroad, Coursera/edX (DRM-free), file hosts (Mega/Rapidgator/MediaFire)
NOT SUPPORTED: Netflix, Prime, Disney+, HBO, Hulu, Peacock, Apple TV+, Udemy Widevine test, some Coursera
DETECTION + message: Yes

## Current State (2026-10-28)
Engine A: WORKING, tested
Queue: WORKING, tested, cancel fix applied
Engine B (media.py): IN PROGRESS
License: NOT STARTED
UI: NOT STARTED
Extension: NOT STARTED
Installer: NOT STARTED
Website: NOT STARTED

End of master plan.
