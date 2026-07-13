# TOKSO BOT Premium Desktop UI Design

**Date:** 2026-07-13
**Status:** Approved in conversation; awaiting written-spec review
**Scope:** Premium Windows application shell, Device Fleet dashboard, and persistent theme selection

## 1. Purpose

Replace the current functional but minimal PySide6 device window with a polished desktop interface that can become the stable visual foundation for TOKSO BOT. The redesign must preserve the verified device-discovery and Wi-Fi connection behavior while providing a navigation shell that can accommodate later workflow, product, run, and log capabilities without presenting roadmap items as implemented.

The product name displayed in the interface remains **TOKSO BOT**.

## 2. Design Goals

- Make the Windows application look credible as a commercial automation product.
- Keep device operations easy to understand when one or many Android devices are connected.
- Provide three complete visual themes so operators can change the atmosphere of the application.
- Use glass, translucency, glow, depth, and motion with restraint so readability and performance remain strong.
- Preserve the existing UI-to-controller boundary: UI widgets do not invoke ADB or subprocesses.
- Avoid exposing sensitive device information in fixtures, documentation, development screenshots, or logs.

## 3. Information Architecture

The main window uses a persistent left sidebar and a page-oriented content area.

### 3.1 Sidebar

The sidebar contains:

1. Dashboard
2. Devices
3. Workflows
4. Products
5. Runs
6. Logs
7. Settings

The current milestone implements a premium application shell, the Device Fleet experience, and Settings/Appearance. Other destinations may be represented in navigation for orientation, but their content must truthfully describe the verified state and must not imitate completed functionality.

The sidebar includes the TOKSO BOT brand mark, a compact product label, a clear active-page state, and a collapse-friendly structure for future smaller layouts.

### 3.2 Header

The page header contains:

- current page title and short context;
- fleet connection summary;
- ready-device count;
- page-level primary action where applicable;
- window-level theme access when space permits.

### 3.3 Content Surface

Content is composed from reusable cards, badges, buttons, fields, tables, empty states, and toast notifications. Spacing, corner radii, typography, and state colors come from shared design tokens rather than page-specific values.

## 4. Device Fleet Experience

The Device Fleet page is the operational focus of this milestone.

### 4.1 Fleet Summary

Summary cards show counts for:

- connected devices;
- devices ready for automation;
- devices requiring attention.

Summary values are derived from the existing controller state. Loading, empty, and error states must be distinct.

### 4.2 Connection Controls

The existing refresh and Wi-Fi connection actions remain available. Wi-Fi connection uses a clearly labelled endpoint field and a primary connect button. Refresh provides immediate busy feedback without freezing the window. Validation and connection failures are shown in a visible, non-destructive status surface or toast.

### 4.3 Device Table

The device table remains read-only and selection-friendly. It preserves the currently verified data contract while presenting:

- operator-safe device label or serial representation;
- model where available;
- connection transport, including USB or Wi-Fi;
- health or readiness state.

Selected rows receive a restrained highlight. Status badges use semantic colors consistently across all themes. The application may display information needed by the local operator, but real identifiers must not be copied into tests, documentation, design mockups, or published artifacts.

## 5. Theme System

TOKSO BOT ships with three first-class themes.

### 5.1 Obsidian Aurora

This is the default theme for a first launch. It uses deep charcoal glass surfaces, violet-to-cyan accents, soft atmospheric gradients, and controlled glow. It establishes the primary TOKSO BOT visual identity and suits creative automation work.

### 5.2 Midnight Steel

This theme uses near-black and steel-blue surfaces with electric-blue accents. Glass effects are more restrained, contrast is stronger, and the result feels technical and enterprise-oriented.

### 5.3 Adaptive Frost

This is the light theme. It uses translucent white surfaces, cool neutral backgrounds, indigo accents, subtle shadows, and dark text with sufficient contrast. It must remain visually related to the two dark themes rather than appearing as a separate product.

### 5.4 Theme Selection and Persistence

Settings contains an Appearance section with one preview card for each theme. Selecting a card applies the theme immediately without restarting the application. The chosen theme is stored locally and restored at the next launch. If no valid stored selection exists, the application falls back to Obsidian Aurora.

The persistence layer stores only the theme identifier. It does not store credentials, device identifiers, or account information.

### 5.5 Design Tokens

Each theme supplies the same semantic token set, including:

- application background and atmospheric accents;
- sidebar, header, card, elevated card, and input surfaces;
- primary and secondary text;
- borders, separators, and focus rings;
- primary, hover, pressed, and disabled actions;
- success, warning, error, and in-progress states;
- selection, table hover, and row-divider colors;
- shadow, glow, and overlay intensity.

Components consume semantic tokens and must not branch on theme names.

## 6. Glass and Transparency

Glass styling is simulated with layered translucent colors, borders, gradients, and shadows that PySide6 can render reliably. Native platform blur may be added only as a progressive enhancement; the interface must remain complete and readable when native blur is unavailable.

Transparency is never applied so strongly that text or table rows lose contrast. Large text surfaces and dense tables use more opaque backgrounds than decorative cards. Focus indicators remain visible in every theme.

## 7. Motion and Feedback

- Page changes use a short fade of approximately 150-200 milliseconds.
- Buttons provide hover, pressed, focus, and disabled feedback.
- Device rows receive a subtle selection transition.
- Active connection states may use a low-intensity pulse.
- Refresh and connection actions expose busy states without blocking the UI.
- Success, warning, and error notifications appear promptly as transient toasts, with important errors also remaining in a persistent status area when needed.
- Motion is reduced or disabled when the operating-system reduced-motion preference can be detected, and the design remains understandable without animation.

Animation must not delay an operation or create a false impression that an operation has succeeded.

## 8. Component Structure

The UI should be decomposed into reusable presentation components rather than growing a single large main-window class. Expected responsibilities include:

- `MainWindow`: window composition and page routing;
- application shell/sidebar/header widgets;
- Device Fleet page and its summary, connection, table, empty, and error components;
- Settings/Appearance page and theme-preview controls;
- theme registry, semantic theme data, stylesheet builder, and preference store;
- lightweight motion and toast helpers.

Exact module names are implementation-plan decisions. Domain code remains independent of Qt. UI components receive state and emit intent; controllers and services perform device work.

## 9. State and Error Handling

The interface distinguishes:

- initial state before a scan;
- loading or connection in progress;
- no devices found;
- one or many ready devices;
- unauthorized, offline, or otherwise unavailable devices;
- invalid Wi-Fi endpoint;
- recoverable controller or ADB errors.

A failed refresh must not erase the last known device list unless the controller establishes that the devices are gone. Error messages must be actionable and must not expose raw sensitive identifiers or secrets.

## 10. Accessibility and Scaling

- Text and essential controls meet practical contrast targets in all three themes.
- Keyboard focus is visible.
- Navigation, theme cards, device rows, and connection controls are keyboard reachable.
- Status is conveyed by text or icon in addition to color.
- Layout supports Windows display scaling and remains useful on laptop-sized windows and larger monitors.
- Decorative effects degrade gracefully on lower-performance systems.

## 11. Compatibility

The redesign must preserve the existing public widget behavior required by the current tests and controller integration, or provide an intentional compatibility layer during refactoring. Verified refresh and Wi-Fi connection behavior must not regress.

The known harmless Qt DPI warning is not treated as a UI feature. Startup must still present a single intentional main window.

## 12. Testing Strategy

Implementation follows focused test-driven development. Coverage must include:

- Obsidian Aurora as the default with no stored preference;
- immediate switching among all three themes;
- persistence and restoration of the selected theme;
- fallback from an unknown or invalid stored theme;
- page navigation and active-page indication;
- preservation of the existing refresh and Wi-Fi controller signal flows;
- Device Fleet loading, empty, populated, and error states;
- accessibility-oriented properties that can be validated reliably;
- window creation under the offscreen Qt test environment.

Final verification follows the repository requirements: full offscreen `python -m pytest`, `python -m ruff check .`, `python -m mypy src`, and `git diff --check`.

## 13. Non-Goals for This Milestone

This redesign does not claim to implement:

- a complete visual workflow builder;
- Android UI actions for Google Labs/Whisk, TikTok, or Shopee;
- marketplace product ingestion;
- account switching or publishing automation;
- CAPTCHA, OTP, MFA, verification, or platform-security bypasses.

Those capabilities remain governed by the approved product architecture and future milestone plans. The navigation shell is prepared for expansion without presenting those roadmap items as available.

## 14. Acceptance Criteria

The design is implemented successfully when:

1. The application launches into a polished Obsidian Aurora shell by default.
2. Settings can switch immediately among Obsidian Aurora, Midnight Steel, and Adaptive Frost.
3. The selected theme persists across application restarts.
4. Device refresh, USB/Wi-Fi representation, and Wi-Fi connect behavior continue to work through the controller boundary.
5. Loading, empty, ready, attention, and error states are visually distinct.
6. The UI remains readable and usable without native blur or animation.
7. Existing sensitive device identifiers do not appear in new source fixtures, documentation, or screenshots.
8. Automated verification and static checks pass with fresh evidence recorded in project documentation.
