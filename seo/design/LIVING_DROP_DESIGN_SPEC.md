# PROJECT: ZOIRIS — THE LIVING DROP
## Visual & Technical Design Specification (Homepage Experiment `/`)

### 1. Character Identity & Silhouette Rules
- **Name:** Living Drop (Zoiris Water-Drop Mascot)
- **Brand Lineage:** Directly evolved from the glossy aqua water droplets featured in the official `public/images/zoiris-logo.png` emblem of **Zoiris Cleaning Services LLC**.
- **Unmistakable Silhouette:** Pure floating organic water droplet — gently pointed droplet crown curving softly upward (`+1.38u`), full buoyant rounded belly (`r = 1.00u`), softly cushioned floating base (`-1.02u`). Strictly **no legs, no feet, no clothing, no cape, no human torso, no superhero accessories**.
- **Material & Optical Realism:**
  - Outer shell (`WaterShellMat`): glTF 2.0 `KHR_materials_transmission` (`0.88`), `KHR_materials_ior` (`1.333` — water), `KHR_materials_volume` (`attenuationColor: #0EA5E9`), `KHR_materials_clearcoat` (`1.0`, roughness `0.02`), studio HDR `RoomEnvironment` Fresnel reflections, and subtle live vertex fluid oscillation.
  - Inner caustic core (`InnerCore`): Inset translucent sapphire-aqua caustic glow (`#38BDF8` / `#0EA5E9`) plus 4 suspended internal crystalline micro-bubbles (`InnerBubble0..3`) for rich depth over both light alabaster (`#F7F6F2`) and dark midnight-navy (`#131830`) homepage sections.
- **Expressive Face & Integrated Limbs:**
  - Large glossy sapphire-cyan eyes (`128×128` radial iris texture embedded directly in `.glb`) with deep pupils, dual specular catchlights, translucent aqua blinking eyelids, floating eyebrow crests, normal + excited smiles, and reactive soft blush cheeks.
  - Integrated translucent water-tendril arms (`ArmLeftShoulder → ArmLeftForearm → HandLeft`, `ArmRightShoulder → ArmRightForearm → HandRight`) crafted from the same refractive liquid material so they wave and hold miniature tools naturally.
  - 6 orbiting spherical micro-droplets (`OrbitDrop0..5`) trailing organically around the character.

### 2. Real 3D Asset Pipeline (`/public/assets/models/`)
Generated deterministically via `scripts/3d/generate_living_drop_glb.py` (standard glTF 2.0 binary `.glb` with embedded PNG textures):
1. `public/assets/models/zoiris-living-drop.glb` — Rigged Living Drop mascot (`DropRoot` hierarchy with 28 named animation nodes).
2. `public/assets/models/zoiris-spray-bottle.glb` — Frosted-crystal miniature spray bottle with inner aqua liquid, dip tube, Zoiris indigo collar, white/navy ergonomic sprayer shroud, articulated hinged `SprayTrigger`, `NozzleTip` emitter marker, and curved front label textured verbatim with **`public/images/zoiris-logo.png`** (zero AI-generated lettering).
3. `public/assets/models/zoiris-squeegee.glb` — Deep-navy & violet ergonomic handle, brushed-chrome T-bar channel, translucent electric-aqua silicone wiper blade, plus `BladeLeft` and `BladeRight` screen-space wipe markers.

### 3. Visual Reference Sheet (`/seo/design/`)
- `seo/design/living-drop-reference-sheet.png` — Studio-lit 8-panel character turnaround & pose reference sheet rendered **directly from the actual rigged `.glb` 3D assets** to guarantee 100% geometric and material consistency across every animation:
  1. **Front View**
  2. **Side View**
  3. **Three-Quarter View**
  4. **Back View**
  5. **Facial Expressions** (Friendly Blink · Curious Glance · Excited Smile)
  6. **Wave Pose** (with sculpted frosted-glass `"HEY!"` speech bubble)
  7. **Spray Bottle Interaction Pose** (holding the real Zoiris-logo spray bottle)
  8. **Floating & Squeegee Pose** (buoyant floating sweep with Zoiris squeegee)

### 4. All 14 Character Animation Controls
1. `idleFloat` — Multi-harmonic buoyant vertical & horizontal float + gentle organic squash/stretch.
2. `eyeBlink` — Randomized natural double/single eyelid closure (`EyelidLeft`/`EyelidRight`) + triggered blinks on scene transitions.
3. `smileMorph` — Smooth crossfade between warm subtle `SmileNormal` and joyful `SmileExcited` + cheek lift.
4. `lookAtVisitor` — Continuous pointer-tracking eye/pupil & subtle head-pitch/yaw look-at.
5. `waveHand` — Friendly raised right water-arm wave with forearm oscillation & wrist tilt.
6. `floatDownward` — Scroll-velocity-reactive fluid descent along sinusoidal side-margin trajectory.
7. `rotateBody` — Smooth yaw/roll banking into horizontal drift curves & dramatic camera turns.
8. `reachForObject` — Expressive dual-arm reach toward entering spray bottle or squeegee.
9. `grabSprayBottle` — Cupped water hands lock onto the Zoiris bottle neck/body and lift it forward.
10. `squeezeTrigger` — Hinged `SprayTrigger` pivots cleanly inward with finger recoil synchronized to spray pulses.
11. `sprayWater` — High-velocity 3D pressurized aqua mist cone emitted directly from `NozzleTip` toward lens + triggers screen-water droplet impacts.
12. `reactExcitedly` — Joyful buoyant hop, widened excited smile, blush rise, micro-bubble burst, and optional 360° celebratory spin.
13. `wipeScreen` — Two-pass cross-viewport squeegee glide (`right → left`, `left → right`) whose projected `BladeLeft–BladeRight` segment physically clears water droplets along the blade edge.
14. `shakeOffDroplets` — Crisp playful liquid shiver scattering glistening radial water droplets.

### 5. Bidirectional 5-Act Scroll Choreography (GSAP ScrollTrigger · Zero Scroll Hijacking)
Normal browser scrolling drives `progress` (`0.00 → 1.00`) smoothly both **forward and backward**:
- **Act A (`0.00 – 0.14` · Hero Greeting):** Floats smoothly onto the right hero margin, blinks, faces visitor, waves right hand, reveals custom frosted-glass `"HEY!"` speech bubble.
- **Act B (`0.14 – 0.42` · Following Visitor):** Drifts smoothly along curved side margins through Precision, Transformation, and Services, banking subtly, looking around, blinking, reacting to scroll velocity/direction.
- **Act C (`0.42 – 0.60` · The Zoiris Spray Bottle):** Notices right margin; Zoiris-branded spray bottle enters; mascot reaches, grabs, lifts, pivots toward camera with excited smile.
- **Act D (`0.60 – 0.78` · Spray the Screen):** Squeezes trigger twice → 3D mist bursts toward camera → fullscreen WebGL/GPU-accelerated Screen-Water Physics Simulation splashes refractive droplets, optical caustics, Fresnel glints, and scroll-reactive gravity trails across the viewport without obscuring text readability.
- **Act E (`0.78 – 1.00` · Wipe & Finale):** Notices water, stows bottle, grabs Zoiris squeegee, wipes the glass crystal-clean in two physical sweeps, turns warmly to visitor with a celebratory smile and gestures toward Zoiris services & `#quote`.

### 6. Interactivity, Optional Audio, Scope & Performance Guardrails
- **Interactivity:** Pointer hover look-at; 1st click/tap cute bounce + blush + floating water bubbles; 2nd click/tap playful 360° spin + droplet shake; mobile touch tap support.
- **Optional Audio:** Muted by default (zero autoplay). Explicit user click on the subtle Audio toggle activates synthesized friendly `"Hey!"` water chime, spray mist hiss, and rubber squeegee squeak via Web Audio API.
- **Strict Homepage-Only Scope (`/`):** Injected solely on `/` via `src/components/living_drop_experience.html`; 0 changes to all other 776 pages.
- **Performance & Accessibility:** Lazy-booted after initial paint / first user interaction (`0 ms` TBT impact, `0` CLS), `pointer-events: none` on full-viewport canvases with targeted hitbox over the mascot only, reduced-motion static graceful fallback, mobile DPR & droplet budgeting, and `document.hidden` pause.
