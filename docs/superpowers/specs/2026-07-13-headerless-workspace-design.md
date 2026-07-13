# Headerless Workspace Design

Date: 2026-07-13
Status: Approved through explicit annotated screenshot direction

## Goal

Remove redundant page-level chrome so the selected sidebar item is the sole page identifier and the
workspace begins immediately with useful content.

## Layout rules

- The shared workspace no longer renders `page_title`, `page_subtitle`, or `page_status`.
- Dashboard begins directly with the connected-phone thumbnail wall. Its fleet summary chips,
  Refresh button, and Devices shortcut are removed because discovery and fleet status belong to the
  Devices page.
- Devices begins directly with its compact metrics, connection controls, and fleet table. The
  `Device Fleet` title, subtitle, and `Live device operations` badge are removed.
- Workflows begins directly with its workflow content. The large `Workflows` title, subtitle, and
  backend-status badge are removed.
- Products, Runs, Logs, and Settings follow the same rule: their sidebar selection supplies context,
  while their first useful card remains visible.
- Operational status is retained only where it is actionable: device connection status stays in the
  connection card, workflow progress stays in the workflow card, and toast feedback stays global.

## Spacing

The workspace keeps a small outer safety margin so content does not touch the sidebar or window
edge. It does not reserve vertical space for a header. Dashboard uses the smallest margin because
its thumbnail grid should start at the upper-left of the workspace.

## Compatibility

- Existing navigation keys, device refresh wiring, workflow execution, themes, toasts, and device
  table behavior remain unchanged.
- Removed dashboard controls are not hidden duplicates; they are deleted from the widget tree and
  their forwarding connections are removed.
- Accessibility continues through checked sidebar navigation buttons and accessible names on the
  first actionable control in each page.

## Flexible phone panel

The focused phone controller uses the approved flexible panel option:

- the default size is balanced for a typical 1280x800 workspace instead of being derived only from
  the phone aspect ratio;
- the panel remains draggable inside the Dashboard and becomes user-resizable from its edges and
  corners;
- resizing is clamped to the Dashboard workspace with minimum and maximum bounds;
- the phone screen preserves its source aspect ratio and remains the dominant surface;
- the title bar is compact, with 28-pixel action buttons that do not overpower the device alias;
- the right toolbar is 58 pixels wide, with readable icons and labels that do not wrap or clip;
- automatic workspace resize clamps the existing user-selected size rather than resetting it;
- reopening a panel in the same application session preserves its most recent size.

The screenshot action remains visibly disabled until it has a real implementation. No decorative
or nonfunctional phone action is added.

## Verification

Automated Qt tests must first fail against the current shared header, Dashboard toolbar, fixed phone
panel size, oversized header actions, and narrow toolbar. They then verify the new layout, resizing
and aspect behavior, page top positions, and Devices ownership of refresh plus fleet metrics. All
existing offscreen tests, Ruff, mypy, and diff checks must pass before handoff.
