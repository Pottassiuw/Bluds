# Design system and acceptance

Status: proposed tokens and client targets pending visual and performance validation. [Gothic Engineering](../design-brief.md) defines the art direction.

## Theme and tokens

Red, black and white anchor the brand. The light theme uses ivory, dark ink and crimson. Shade values below are proposals. Name tokens by role and validate the rendered foreground/background pairing in hover, focus, pressed, selected, disabled and error states.

| Token role | Dark | Light | Use |
|---|---|---|---|
| Background | `#0A090B` | `#FAF7F0` | Main window |
| Sidebar | `#100E11` | `#F1EBE0` | Navigation |
| Surface | `#171418` | `#FFFDF8` | Panels |
| Raised | `#211D22` | `#FFFFFF` | Menus and inspectors |
| Decorative border | `#322C32` | `#DED3C7` | Quiet dividers |
| Control boundary | `#817881` | `#786E74` | Inputs and relevant edges |
| Dried Blood | `#52121D` | `#F8DDE0` | Selected tint with an outline and label |
| Oxblood | `#82182A` | `#82182A` | Primary action fill with ivory label |
| Crimson | `#CC263D` | `#A91E32` | Brand marks and motion |
| Scarlet | `#FF6572` | `#A91E32` | Brand link text with underline where needed |
| Antique Gold | `#C5A16A` | `#755322` | Focus and warmer accents |
| Primary text | `#EFE9E3` | `#211820` | Main copy |
| Secondary text | `#AAA1A6` | `#5F535B` | Metadata |
| Operational states | Label and icon with muted neutral, cyan, warm gold, green or failure rose | Darker matching inks | Assign a unique icon and text to each [state](../design-brief.md#seven-presentation-states). Use a distinct error icon and description for failures |
| Bot identity | Role fill and contour | Role fill with dark contour | Names use normal text colors. Color supplements the silhouette |

Use a 2 px focus ring with an offset to keep it against a contrasting surface. Use the light neutral outline on an oxblood control when there is no room for an offset. Selection uses a leading marker or check and persistent text. Link, action, disabled and destructive styles use the same semantics across surfaces. Differentiate a destructive command with its label and confirmation when needed.

Use these accent pairs for icons or short status labels on neutral surfaces. Test any tinted background separately.

| State token | Dark | Light |
|---|---|---|
| Idle and Offline | `#AAA1A6` | `#5F535B` |
| Working | `#8CCACB` | `#205D63` |
| Waiting for you | `#E3BA7B` | `#755322` |
| Waiting | `#BBB0D8` | `#5B4977` |
| Done | `#9FC5A5` | `#2D603D` |
| Failed | `#F6A5AE` | `#9C263E` |

Start with spacing steps of 4, 8, 12, 16, 24 and 32 logical pixels. Comfortable lists use a 36 px minimum row and Compact uses 28 px, with at least 24 px targets for isolated controls. Use three elevation steps (base, raised, overlay) with surface contrast and light shadow only when needed. Build one icon set on a 24-unit grid. Use explicit icon labels for unfamiliar actions and keep decorative art out of accessibility trees.

Reserve original gothic lettering for the wordmark, Cinzel or Cormorant Garamond for short display moments, Hanken Grotesk or Geist for operations, and Iosevka or JetBrains Mono for code and logs. Custom pixel lettering is limited to terminal branding. Review small text at normal and 200% scale, ambiguous glyphs (`0O1Il`), monospace alignment and Portuguese strings with `ã ç é ô Á Ê` and combining accents. Choose exact font files only after checking their license, reserved names, redistribution notices and glyph coverage. Upstream candidates publish open font licenses. [Cinzel](https://github.com/NDISCOVER/Cinzel), [Cormorant](https://github.com/CatharsisFonts/Cormorant), [Hanken Grotesk](https://github.com/google/fonts/tree/main/ofl/hankengrotesk), [Geist](https://vercel.com/font), [Iosevka](https://github.com/be5invis/Iosevka), [JetBrains Mono](https://www.jetbrains.com/lp/mono/)

## Motion

Use motion to confirm a real event, mark a change of focus or explain a path. Treat stylized liquid droplets, masks, surface tension, metaballs and gothic seals as authored effects. Use a short pulse on active Workflow edges and local reactive lighting for selection. Application interactions remain available throughout animations. Latest authoritative state wins and an interrupted animation lands in that state.

| Moment | Proposed timing and behavior | Reduced motion |
|---|---|---|
| Startup | Low-intensity 180–300 ms seal reveal. Status and controls available immediately | Static mark and status |
| Onboarding | Optional 240–400 ms ink reveal when opening a new step. Back or next interrupts it | Immediate step with heading focus |
| Bot creation | 200–300 ms silhouette reveal after daemon confirmation, once per creation | New portrait and polite confirmation |
| Bot switching | 120–180 ms crossfade in portrait only. Focus and data swap immediately | Instant swap |
| Task completion | 180–240 ms contained amber accent after a confirmed transition | Checkmark and timestamp |
| Approval requested | 120–180 ms emphasis on entry. Keep a static label and count afterward. Do not steal focus | Static hand icon, label and consolidated polite announcement |
| Workflow progress | 180–250 ms pulse on a visible edge for an actual transition. Coalesce bursts | Static edge style and textual step state |
| Connection activation | 120–180 ms link accent after an authoritative connection change | Persistent connected label |
| Loading | Show text or a static skeleton when needed. Update progress when known | Same, with no shimmer |
| Empty state | Static by default. Optional 180–240 ms one-shot illustration reveal | Static art and action |
| Error | Show error and recovery action immediately. Optional 120 ms border treatment | Static icon, label and message |

Pause animation when minimized, obscured or off-screen, while idle, in Compact mode, or when performance degrades. No autoplay loops in operational rows or logs. Workshop ambience is user-pausable and limited to visible activity. The landing signature has a separate storyboard and budget. [Landing page](landing-page.md)

## Acceptance and performance

Target [WCAG 2.2 AA](https://www.w3.org/TR/WCAG22/) for the web and apply equivalent checks to native desktop. Validate against a clean Linux Wayland and X11 setup, high-DPI at 1× and 2×, and keyboard-only and Orca screen reader sessions.

- Text contrast is at least 4.5:1, or 3:1 for large text per WCAG. Meaningful control boundaries, focus and graphics target at least 3:1. Test both themes in enabled interactive states. Color is supplemental for all operational states.
- Complete an owner request, approval, Task inspection, Factory comparison and canvas editing via keyboard alone. Visible focus remains unobscured by panels, overlays or scrolling. Dialogs return focus on dismissal. Provide non-drag alternatives for graph connections, node movement and panel rearrangement. Shortcut collisions must not capture typing.
- Screen readers announce control name, role and value. Use native accessibility semantics for lists, tabs, dialogs and tables. Announce meaningful updates once. Canvas nodes, edges and actions are available through the structured outline. Keep CLI text fallback usable without colors, cursor motion or glyph art.
- Test density modes at 1024×768 and 1440×900 logical pixels, 200% text/UI scale and long Portuguese labels. Collapse auxiliary panels before clipping actions. Web copy reflows at 320 CSS pixels. For code, diffs and graphs where two axes matter, constrain scrolling to the content area and keep accessible alternatives.
- Reduced motion disables decorative transitions, loops and parallax. Nothing flashes more than three times per second. Provide pause for moving content, static art on low-performance clients and no background animation passes when hidden. Closing all clients leaves the headless daemon working. Verify it in a clean install without a graphics stack.

### Proposed client budgets

Measure client process-tree memory, CPU, frame times and perceived response independently of daemon time. Baseline a 4-core Linux laptop with integrated graphics and 8 GB RAM, then test a 2-core/4 GB client with software rendering. Use 5-minute idle/active captures, 4/10/25/100 Bot fixtures, 1× and 2× DPI, and repeat connected, reconnect, reduced-motion and GPU-unavailable cases. These are targets, pending measurements.

| Surface | Proposed budget and measurement |
|---|---|
| Daemon | Preserve the [existing capacity and recovery targets](../roadmap.md#scale). Measure on Pi 4 and PC without clients and with an attached active client |
| CLI | p95 under 150 ms to text or prompt for local actions, excluding network requests. Target ≤50 MiB peak RSS for status and text audit inspection with paged records. Test over SSH at 80×24 |
| Desktop idle | ≤200 MiB process-tree RSS and <1% of one CPU core averaged over 5 minutes in Compact with no state changes. No scheduled frames with the window hidden |
| Desktop active | p95 ≤100 ms from local input to visible feedback, ≤350 MiB RSS with 100 Bots loaded and multiple contexts. Time remote completion separately |
| Workflow canvas | Test 100 blocks and 150 edges, p95 ≤16.7 ms/frame during pan/zoom on the baseline. Target ≤33.3 ms on the low-end client, or the structured view. Test keyboard actions and no hidden rendering |
| Character animation | Up to four simultaneously animated visible characters. p95 added frame time ≤4 ms on the baseline for the Workshop scene. Reduce layers and use static poses when this fails |
| Landing page | Target LCP ≤2.5 s, INP ≤200 ms and CLS ≤0.1 at p75 when field data exists, split mobile/desktop. For prototypes use throttled mobile lab runs, ≤750 KiB first-load transfer including hero and fonts, and defer optional effects. On baseline aim for 60 fps and fall back to stills when mobile cannot sustain 30 fps. [Core Web Vitals](https://web.dev/articles/vitals) |

Report hardware, OS, scale, fixture size, renderer and profiling tool with every measurement. Record separately when a fallback is active. A prototype meets the target only in the tested configuration.
