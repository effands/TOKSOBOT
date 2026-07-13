# TOKSO BOT Dashboard Phone Wall Density Design

Date: 2026-07-13  
Status: Approved design; awaiting written-spec review  
Scope: Move the live phone wall to Dashboard and compact the Device Fleet controls

## 1. Goal

Make connected Android devices the primary content of TOKSO BOT's Dashboard. Preview cards begin at
the upper-left, remain compact when only one device is connected, and scale into a dense responsive
phone-farm grid. Device connection and diagnostic controls remain available without consuming most
of the live-control workspace.

The selected visual direction is **A - Compact Control Wall**. It takes density cues from phone-farm
software references while retaining TOKSO BOT's existing navigation, three themes, glass cards,
status language, and truthful backend labels.

## 2. Information Architecture

### 2.1 Dashboard becomes the live operations home

Dashboard is the first page shown after launch. Its content is:

1. a compact fleet toolbar;
2. the responsive live phone grid;
3. the existing focused-device controller when a card is double-clicked.

The compact toolbar displays connected, ready, and attention counts as small status chips rather
than three tall metric cards. It also provides Refresh Devices and a shortcut to the Devices page.
It does not contain the Wi-Fi endpoint form or the device table.

### 2.2 Devices remains the connection and diagnostics page

Devices keeps USB discovery, Wi-Fi endpoint connection, Fleet Table, connection state, and device
details. Its vertical padding, card margins, metric height, and spacing are reduced so the page is
more efficient. The Control Wall switch is removed from Devices because the wall has one canonical
home on Dashboard.

The same device discovery snapshot updates both pages. There is still one `ControlWall` instance,
one `ScreenFleetController`, and one preview session per device; moving presentation ownership must
not create duplicate sessions or a second discovery mechanism.

## 3. Dashboard Layout

The Dashboard body uses a zero-waste vertical layout:

- outer page margins: zero inside the existing workspace frame;
- toolbar height: approximately 48-58 px;
- toolbar contents: compact status chips on the left, actions on the right;
- gap between toolbar and grid: approximately 10-12 px;
- phone grid starts at row 0, column 0 and aligns to the upper-left;
- unused horizontal space stays empty instead of stretching a single card.

Compact preview cards target a width of 180-220 px and preserve the device's portrait aspect ratio.
Cards use a fixed preferred width plus a bounded minimum/maximum, so one phone looks like a phone
instead of expanding into a landscape panel. More cards wrap responsively into additional columns.
The existing ten-device limit and scrolling behavior remain.

Each card continues to show a safe alias, connection status, measured FPS, group selection, and the
truthful `ADB FALLBACK` badge. Double-click opens the focused controller in the same Dashboard area.
Closing focus returns to the grid.

## 4. Focused Device Layout

Focused mode prioritizes the phone image:

- header actions fit in one compact row;
- the phone is centered at its preserved aspect ratio;
- Back, Home, and Recent form a compact bottom toolbar;
- surrounding margins are reduced without placing buttons over Android content;
- reconnect, screenshot, and close remain visible.

Focused mode does not duplicate or restart the device session. It renders the latest frame from the
same wall/controller state and routes normalized commands through the same command boundary.

## 5. Device Page Compaction

The Devices page keeps its current behavior while reducing wasted space:

- metric cards use a compact height and smaller internal padding;
- the connection card uses a tighter header and row spacing;
- page section gaps are reduced;
- Fleet Table begins higher on the page;
- the removed Control Wall switch leaves no blank mode row;
- the table still expands to consume remaining vertical space.

USB and Wi-Fi behavior, read-only rows, serialized connection requests, distinct empty/error states,
and theme styling must not regress.

## 6. Data Flow and Ownership

`MainWindow.set_devices()` updates the table, compact metrics, Dashboard toolbar, and the single
Dashboard `ControlWall`. `MainWindow.devices_changed` continues feeding `ScreenFleetController`.
The application composition remains:

```text
Device discovery -> MainWindow.set_devices()
                 -> Devices table and compact metrics
                 -> Dashboard ControlWall membership
                 -> devices_changed -> ScreenFleetController sessions
```

UI code does not invoke subprocesses. Domain code does not import Qt. No new device identifiers,
screen contents, or account data are persisted.

## 7. Responsive and Theme Behavior

The layout must remain usable at the existing minimum window size and at maximized desktop sizes.
All three themes apply through semantic selectors. Compact dimensions are shared across themes;
only palette values differ. Long aliases and status labels elide or remain bounded rather than
increasing card width.

## 8. Verification

Focused TDD covers:

- Dashboard is the default page;
- Dashboard owns the single Control Wall;
- device snapshots create cards on Dashboard without duplication;
- one card remains bounded and aligned upper-left;
- multiple cards wrap from left to right;
- Devices contains no Control Wall mode switch;
- Devices retains connection/table behavior with compact metrics;
- focus open/close and control routing remain functional.

The complete offscreen test suite, Ruff, mypy, and diff check remain mandatory. Native visual review
uses fictional identities and synthetic frames for one, four, and ten devices under all three
themes. One authorized-device smoke verifies that the live frame appears on Dashboard without
retaining its screen or identity.

## 9. Explicit Non-Goals

This layout change does not implement scrcpy high-FPS streaming, workflow authoring, Flow/Whisk
generation, TikTok posting, yellow-cart selection, account switching, or automated publishing. It
does not copy third-party branding or controls unrelated to the current TOKSO BOT feature boundary.
