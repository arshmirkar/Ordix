# Three.js Single-File Rules

## Output & Structure
- Output ONLY one complete, untruncated HTML file inside a single ```html block. No prose, no `// TODO`, keep total file under 220 lines.
- Put ONE `<script type="importmap">` in `<head>` with exact plain URLs:
  <script type="importmap">
  { "imports": { "three": "[https://unpkg.com/three@0.160.0/build/three.module.js](https://unpkg.com/three@0.160.0/build/three.module.js)", "three/addons/": "[https://unpkg.com/three@0.160.0/examples/jsm/](https://unpkg.com/three@0.160.0/examples/jsm/)" } }
  </script>
- Put ONLY ONE `<script type="module">` at the end of `<body>`. Never add a second `<script>` tag or restart mid-file.
- Start `<script type="module">` with:
  `import * as THREE from 'three';`
  `import { OrbitControls } from 'three/addons/controls/OrbitControls.js';`
  Use `new OrbitControls(camera, renderer.domElement)` (NEVER `new THREE.OrbitControls`).
- Use flat top-level variables and plain functions—NO `class` wrappers, NO `this.`, and NEVER redeclare a variable name.

## Scene, Lights & Geometry
- Create all geometries, materials, meshes, and lights once during setup (never inside `animate()`).
- Always set `camera.position.set(x, y, z)` at `2.5R–3.5R` for scene radius `R`, with `controls.enableDamping = true` and a ground/base mesh added to `scene`.
- Max 4 lights total: 1 `HemisphereLight` or `AmbientLight` (intensity >= 0.6), 1 shadow-casting `DirectionalLight` (intensity 1.2–2.0), and at most 2 `PointLight`s (never inside loops). Use `emissive` materials for neon/glow.
- `BoxGeometry`: use 1 material (or 6, never 2 or 4). Never scale a mesh by its own `width`/`height` after passing them into `BoxGeometry`.
- Stacking & grids: keep all dimensions positive (`> 0.1`). For stacked tiers, track `let currentY = 0;` and place each part at `currentY + h / 2`, then `currentY += h`. For grids, use `col = i % cols` and `row = Math.floor(i / cols)` for `x` and `z`.
- `THREE.Sprite(material)` accepts ONLY a `SpriteMaterial` (never pass a geometry).
- Canvas 2D textures: pass CSS strings (`'#00ffff'`), never numeric hex (`0x00ffff`). Reuse 1 shared `CanvasTexture` per type (no `.color` property, no `.clone()` in loops).
- Particles: use `THREE.Points` + `THREE.PointsMaterial({ size, color, transparent: true })` (add `vertexColors: true` if using a `color` attribute). Never use custom `ShaderMaterial` for particles.

## Animation & HUD
- Top-level `const clock = new THREE.Clock();`. Inside `animate()`, call `const dt = Math.min(clock.getDelta(), 0.05);` and `const t = clock.getElapsedTime();` once per frame. Never mix `performance.now()` ms with seconds.
- For bobbing/floating, save `baseY` and set `obj.position.y = baseY + Math.sin(t * speed) * amp` (NEVER `+= Math.sin(...)`).
- For falling particles, decrement `pos[i * 3 + 1] -= speed * dt` and wrap above `y = 0`, then set `geo.attributes.position.needsUpdate = true`.
- Include a resize handler, minimal HUD, and live FPS computed every 500ms from `frameCount` and `performance.now()`. Always end `animate()` with `controls.update(); renderer.render(scene, camera);` and call `animate();`.
