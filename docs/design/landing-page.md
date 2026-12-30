# Landing page specification

Status: planned design exploration. The site should help a developer understand the project, try an illustrative governance interaction and open the GitHub repository.

## Narrative and content

The hero uses the exact headline, with a line break between sentences:

> Bots that work while you sleep.<br>
> Rules they can't break.

Pair it with “Open source. In early development.” and one primary action, **View on GitHub**. Show that the terminal pilot can repair a failing test in the bundled example. Label the illustrated daemon, desktop and automation explicitly as planned. Use a single strong composition. Lamp-lit engineering desks open into a dark workshop, with quiet space for the headline. On mobile stack the text, CTA and scene, with normal vertical scrolling.

| Section | What visitors learn |
|---|---|
| Hero | A droplet appears in darkness, forms the mark, reveals amber eyes and Vesper, then opens onto the workshop. The headline and CTA are visible from the beginning |
| Interactive product demonstration | An example request starts in chat, goes to an Implementer, passes local Checks, receives independent review and reaches human merge. Visitors can advance, replay or read the stages |
| Meet the crew | Introduce the four Roles by silhouette and responsibility. Compare the same character in native pixel art and 2.5D |
| Governance | Pause at a dependency approval. Show request, scope and reason, and let visitors Allow once or Deny in a labelled simulation. Show the audit outcome and human merge handoff |
| Software Factory and canvas | Show a versioned bundle of rules, Roles and evidence, with a small Workflow in Edit and Observe. Use a read-only demonstration fixture |
| Distributed Runners | Show one headless daemon and separate execution machines. Label the daemon/Runner design as planned and link to measured pilot evidence |
| CLI and desktop | Use real pilot output for the current CLI and an explicitly planned view for the desktop. Explain how the daemon keeps working after closing clients |
| Open source | Link to GitHub and the MIT license, with the same CTA at the close |

Use no invented testimonials, adoption figures or performance claims. Keep headlines, links, buttons and narrative in semantic HTML in normal reading order. Preserve ordinary scrolling, keyboard navigation and focus, still images with meaningful text alternatives, and demo outcomes without any script or GPU. Provide pause and replay for the animation and staged stills with reduced motion or constrained graphics.

## Signature motion and rendering

Let silhouette-shaped pixels resolve into layered 2.5D through flowing crimson ink. Explore a short 1.2–1.8 second reveal that can be skipped, paused and replayed. Experiment with fluid droplets, surface tension and a liquid mask. Metaballs or shader effects earn their place if an authored animation cannot produce the approved transition within the [client budget](system.md#acceptance-and-performance). Keep ambient pointer effects optional and off on mobile. Stop effects when the scene is hidden. Avoid scroll capture.

The previous working brief prescribed WebAssembly before the workload was profiled. Platform selection now follows an evidence gate.

| Technology | Responsibility and gate |
|---|---|
| HTML and CSS | Base layout, accessible controls and small transitions using compositor-friendly properties. Keep this usable with motion off |
| SVG | Simple scalable marks, icons, masks and moderate path choreography. Profile costly filters before use. [SVG reference](https://developer.mozilla.org/en-US/docs/Web/SVG) |
| Prerendered images or animation | Compare for the hero and transformation when fixed timing is acceptable. Measure transfer size, decode and pause controls |
| Canvas 2D | Optional isolated raster layer for a bounded effect when DOM/SVG is expensive. Keep controls and content in HTML. [Canvas API](https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API) |
| WebGL2 and shaders | Consider for a measured GPU advantage on an approved effect. Test startup, context loss and fallback to static frames. [WebGL API](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API) |
| WebGPU | Defer until a capability or performance gap justifies an optional path with compatibility data. [WebGPU API](https://developer.mozilla.org/en-US/docs/Web/API/WebGPU_API) |
| WebAssembly | CPU-side computation option for a profiled hotspot. It does not supply rendering. Compare module size, initialization, data transfer and end-to-end frame cost against JavaScript. [WebAssembly concepts](https://developer.mozilla.org/en-US/docs/WebAssembly/Guides/Concepts) |

Begin feasibility with semantic HTML, CSS and lightweight authored art. Test the same scene on desktop, throttled mobile, reduced motion, keyboard-only and GPU-off before committing to optional rendering. Record results and add an ADR only if a durable technology choice is required. A landing-page renderer has no role in desktop toolkit selection or daemon deployment.
