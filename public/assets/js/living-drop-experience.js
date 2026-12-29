/*!
 * PROJECT: ZOIRIS — THE LIVING DROP
 * Interactive 3D Water-Drop Mascot, GSAP ScrollTrigger Choreography & Screen-Water Physics Engine
 * Scope: Homepage Experimental Showcase (/) ONLY
 */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import gsap from "https://cdn.jsdelivr.net/npm/gsap@3.12.5/index.js";
import { ScrollTrigger } from "https://cdn.jsdelivr.net/npm/gsap@3.12.5/ScrollTrigger.js";

gsap.registerPlugin(ScrollTrigger);

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smoothstep = (e0, e1, x) => {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
};
const range01 = (a, b, x) => clamp((x - a) / (b - a), 0, 1);

/* ============================================================================
 * 1. OPTIONAL WEB AUDIO ENGINE (Zero autoplay — strictly activated by user!)
 * ========================================================================== */
class LivingDropAudio {
  constructor() {
    this.ctx = null;
    this.enabled = false;
  }

  ensure() {
    if (!this.ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) this.ctx = new AC();
    }
    if (this.ctx && this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  setEnabled(on) {
    this.enabled = !!on;
    if (this.enabled) {
      this.ensure();
      this.playHey();
    }
  }

  playHey() {
    if (!this.enabled) return;
    const ctx = this.ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    // Playful bubbly rising "Hey!" water-chime (zero speech-synthesis glitches, bright liquid voice)
    const osc = ctx.createOscillator();
    const osc2 = ctx.createOscillator();
    const gain = ctx.createGain();
    const filter = ctx.createBiquadFilter();
    filter.type = "bandpass";
    filter.frequency.setValueAtTime(1100, now);
    filter.frequency.exponentialRampToValueAtTime(2150, now + 0.16);
    filter.Q.value = 2.4;

    osc.type = "triangle";
    osc.frequency.setValueAtTime(420, now);
    osc.frequency.exponentialRampToValueAtTime(660, now + 0.11);
    osc.frequency.exponentialRampToValueAtTime(790, now + 0.22);

    osc2.type = "sine";
    osc2.frequency.setValueAtTime(840, now);
    osc2.frequency.exponentialRampToValueAtTime(1320, now + 0.18);

    gain.gain.setValueAtTime(0.001, now);
    gain.gain.linearRampToValueAtTime(0.11, now + 0.03);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.30);

    osc.connect(filter);
    osc2.connect(filter);
    filter.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc2.start(now);
    osc.stop(now + 0.32);
    osc2.stop(now + 0.32);
  }

  playBubblePop(pitchBoost = 0) {
    if (!this.enabled) return;
    const ctx = this.ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(360 + pitchBoost, now);
    osc.frequency.exponentialRampToValueAtTime(980 + pitchBoost * 1.4, now + 0.09);
    gain.gain.setValueAtTime(0.001, now);
    gain.gain.linearRampToValueAtTime(0.09, now + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.11);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.12);
  }

  playSprayBurst() {
    if (!this.enabled) return;
    const ctx = this.ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    const len = Math.floor(ctx.sampleRate * 0.24);
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < len; i++) data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (len * 0.42));
    const src = ctx.createBufferSource();
    src.buffer = buf;
    const hp = ctx.createBiquadFilter();
    hp.type = "bandpass";
    hp.frequency.setValueAtTime(3400, now);
    hp.frequency.exponentialRampToValueAtTime(1600, now + 0.22);
    hp.Q.value = 0.9;
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0.001, now);
    gain.gain.linearRampToValueAtTime(0.14, now + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.24);
    src.connect(hp);
    hp.connect(gain);
    gain.connect(ctx.destination);
    src.start(now);
  }

  playSqueegeeGlide() {
    if (!this.enabled) return;
    const ctx = this.ensure();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(920, now);
    osc.frequency.exponentialRampToValueAtTime(1380, now + 0.14);
    osc.frequency.exponentialRampToValueAtTime(1060, now + 0.28);
    gain.gain.setValueAtTime(0.001, now);
    gain.gain.linearRampToValueAtTime(0.045, now + 0.04);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.30);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.31);
  }
}

/* ============================================================================
 * 2. REALISTIC GLASS SCREEN-WATER PHYSICS & OPTICAL REFRACTION ENGINE
 *    WebGL Fragment Shader + Live Droplet Physics (with Canvas2D fallback)
 *    - Individual gravity-weighted teardrop lenses with Fresnel dark rims
 *    - Inverted optical bottom caustics + crisp top-left studio speculars
 *    - Viscous running water trails + micro-mist condensation sheen
 *    - Real-time physical clearing along exact 3D-projected squeegee blade!
 *    - 100% forward & reverse scroll responsive; keeps page text readable.
 * ========================================================================== */
const WATER_VERT = `
  attribute vec2 aPos;
  varying vec2 vUv;
  void main() {
    vUv = aPos * 0.5 + 0.5;
    gl_Position = vec4(aPos, 0.0, 1.0);
  }
`;

const WATER_FRAG = `
  precision highp float;
  varying vec2 vUv;
  uniform vec2 uRes;
  uniform float uMist;
  uniform float uTime;
  uniform vec4 uDrops[56];   // xy = norm screen pos (0..1, y=0 bottom), z = radius px, w = opacity*stretch
  uniform vec4 uTrails[28];  // xy = start norm, zw = end norm (wet streak path)
  uniform float uTrailAlpha[28];
  uniform vec4 uWipeZone;    // x = pass1 left edge (0..1), y = pass2 right edge (0..1), z = active wipe amount, w = blade glow

  float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
  }

  float segDist(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-6), 0.0, 1.0);
    return length(pa - ba * h);
  }

  void main() {
    vec2 px = vUv * uRes;
    vec3 col = vec3(0.0);
    float alpha = 0.0;

    // 1. Subtle organic wet-glass condensation mist around spray center (smooth feathered squeegee wipe — zero horizontal seam!)
    if (uMist > 0.005) {
      vec2 dc = (vUv - vec2(0.5, 0.52)) * vec2(uRes.x / uRes.y, 1.0);
      float radial = smoothstep(0.92, 0.06, length(dc));
      // Organic dual-octave mist sheen (no artificial regular pixel grid)
      float n1 = sin(vUv.x * 38.0 + uTime * 0.4) * cos(vUv.y * 34.0 - uTime * 0.3);
      float n2 = sin((vUv.x + vUv.y) * 72.0) * 0.5 + 0.5;
      float mistTex = 0.65 + 0.35 * (n1 * 0.5 + 0.5) * n2;
      float mistMask = uMist * radial;
      // Smoothly feathered upper & lower wipe bands matching Pass 1 (right->left) and Pass 2 (left->right)
      float upperBand = smoothstep(0.36, 0.58, vUv.y);
      float lowerBand = 1.0 - smoothstep(0.38, 0.62, vUv.y);
      float dry1 = smoothstep(uWipeZone.x - 0.08, uWipeZone.x + 0.08, vUv.x) * upperBand;
      float dry2 = smoothstep(uWipeZone.y + 0.08, uWipeZone.y - 0.08, vUv.x) * lowerBand;
      float wiped = clamp(max(dry1, dry2) * uWipeZone.z, 0.0, 1.0);
      mistMask *= (1.0 - wiped);

      vec3 mistCol = mix(vec3(0.72, 0.92, 1.0), vec3(0.96, 0.99, 1.0), mistTex);
      float mistA = mistMask * (0.065 + 0.075 * mistTex);
      col = mix(col, mistCol, mistA);
      alpha = max(alpha, mistA);
    }

    // 2. Glossy wet sliding trails behind heavy falling droplets
    for (int i = 0; i < 28; i++) {
      float ta = uTrailAlpha[i];
      if (ta <= 0.01) continue;
      vec2 a = uTrails[i].xy * uRes;
      vec2 b = uTrails[i].zw * uRes;
      float d = segDist(px, a, b);
      float w = 3.2 + 2.4 * ta;
      if (d < w * 1.8) {
        float core = smoothstep(w, 0.0, d);
        float rim = smoothstep(w * 1.35, w * 0.55, d) - smoothstep(w * 0.55, 0.0, d);
        vec3 tCol = mix(vec3(0.10, 0.34, 0.58), vec3(0.84, 0.96, 1.0), core * 0.72 + rim * 0.35);
        float tA = (core * 0.18 + rim * 0.24) * ta;
        col = col + tCol * tA;
        alpha = clamp(alpha + tA, 0.0, 0.92);
      }
    }

    // 3. Individual physically-shaded refractive glass water droplets
    for (int i = 0; i < 56; i++) {
      vec4 dr = uDrops[i];
      float rad = dr.z;
      if (rad < 1.5 || dr.w <= 0.01) continue;
      vec2 center = dr.xy * uRes;
      vec2 d = px - center;
      // Fast AABB reject
      if (abs(d.x) > rad * 1.45 || abs(d.y) > rad * 1.95) continue;

      // Gravity-weighted teardrop lens deformation (fuller lower belly, tapered upper tail)
      float stretch = 1.08 + 0.34 * clamp(dr.w, 0.0, 1.0);
      vec2 q = vec2(d.x, d.y / stretch);
      // Taper top half slightly like a real clinging water drop on vertical glass
      float topFactor = smoothstep(0.0, rad, q.y);
      q.x *= 1.0 + 0.32 * topFactor;
      float dist = length(q) / rad;

      if (dist < 1.18) {
        // Subtle soft drop-shadow cast beneath lower rim onto webpage glass
        float shadowDist = length((d + vec2(-rad * 0.08, rad * 0.22)) / vec2(rad, rad * stretch));
        float shadow = smoothstep(1.12, 0.78, shadowDist) * (1.0 - smoothstep(0.82, 0.98, dist)) * 0.24 * dr.w;
        col = mix(col, vec3(0.05, 0.11, 0.24), shadow);
        alpha = clamp(alpha + shadow, 0.0, 0.94);

        if (dist < 1.0) {
          // 3D hemisphere normal of the water meniscus on glass
          vec2 n2 = q / rad;
          float nz = sqrt(max(0.02, 1.0 - dot(n2, n2)));
          vec3 N = normalize(vec3(n2.x, n2.y, nz * 1.15));

          // Fresnel grazing angle (strong dark-navy refraction meniscus rim)
          float fresnel = pow(1.0 - clamp(N.z, 0.0, 1.0), 2.15);

          // Studio light from upper-left (-0.48, +0.62, +0.62)
          vec3 L = normalize(vec3(-0.48, 0.62, 0.62));
          vec3 H = normalize(L + vec3(0.0, 0.0, 1.0));
          float spec = pow(max(dot(N, H), 0.0), 56.0);
          float specSoft = pow(max(dot(N, H), 0.0), 12.0);

          // Inverted bottom caustic focus (real water lens concentrates sky light at its lower belly!)
          float caustic = smoothstep(0.10, -0.82, n2.y) * smoothstep(0.95, 0.25, abs(n2.x)) * (0.45 + 0.55 * fresnel);

          // Chromatic aqua-indigo refraction rim tint
          vec3 rimCol = mix(vec3(0.06, 0.16, 0.38), vec3(0.22, 0.74, 0.98), clamp(-n2.y * 0.7 + 0.45, 0.0, 1.0));
          // Crystal clear interior with subtle sky reflection + glowing lower caustic + dazzling specular pinpoint
          vec3 bodyCol = mix(vec3(0.68, 0.91, 1.0), rimCol, fresnel * 0.85);
          bodyCol += vec3(0.45, 0.88, 1.0) * caustic * 0.85;
          bodyCol += vec3(0.82, 0.96, 1.0) * specSoft * 0.32;
          bodyCol += vec3(1.0, 1.0, 1.0) * spec * 1.45;

          // Edge AA
          float edge = smoothstep(1.0, 0.88, dist);
          // Optical transparency: ultra-clear center (keeps website text legible!), bold dark/bright lens rim & speculars!
          float dropA = edge * clamp(0.14 + fresnel * 0.62 + caustic * 0.42 + spec * 0.95, 0.0, 0.94) * clamp(dr.w * 1.25, 0.0, 1.0);

          col = mix(col, bodyCol, clamp(dropA * 1.15, 0.0, 1.0));
          alpha = clamp(max(alpha, dropA), 0.0, 0.95);
        }
      }
    }

    // 4. Subtle electric-aqua glass shimmer trailing behind the squeegee blade
    if (uWipeZone.w > 0.01) {
      float sheen = exp(-pow((vUv.x - mix(uWipeZone.x, uWipeZone.y, 0.5)) * 18.0, 2.0)) * uWipeZone.w * 0.12;
      col += vec3(0.45, 0.88, 1.0) * sheen;
      alpha = clamp(alpha + sheen, 0.0, 0.95);
    }

    gl_FragColor = vec4(col, alpha);
  }
`;

class ScreenWaterEngine {
  constructor(canvas, isMobile) {
    this.canvas = canvas;
    this.isMobile = isMobile;
    this.maxDrops = isMobile ? 34 : 56;
    this.maxTrails = isMobile ? 16 : 28;
    this.drops = [];
    this.trails = [];
    this.mist = 0;
    this.wipeZone = [1.2, -0.2, 0, 0];
    this.dpr = Math.min(window.devicePixelRatio || 1, isMobile ? 1.25 : 1.75);
    this.width = window.innerWidth;
    this.height = window.innerHeight;
    this.mode = "none";
    this.dropArr = new Float32Array(56 * 4);
    this.trailArr = new Float32Array(28 * 4);
    this.trailAlphaArr = new Float32Array(28);

    this.initWebGL() || this.init2D();
    this.resize();
  }

  initWebGL() {
    try {
      const gl = this.canvas.getContext("webgl", { alpha: true, premultipliedAlpha: false, antialias: false });
      if (!gl) return false;
      const compile = (type, src) => {
        const s = gl.createShader(type);
        gl.shaderSource(s, src);
        gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
          gl.deleteShader(s);
          return null;
        }
        return s;
      };
      const vs = compile(gl.VERTEX_SHADER, WATER_VERT);
      const fs = compile(gl.FRAGMENT_SHADER, WATER_FRAG);
      if (!vs || !fs) return false;
      const prog = gl.createProgram();
      gl.attachShader(prog, vs);
      gl.attachShader(prog, fs);
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return false;

      const buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
      const loc = gl.getAttribLocation(prog, "aPos");
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

      this.gl = gl;
      this.prog = prog;
      this.uRes = gl.getUniformLocation(prog, "uRes");
      this.uMist = gl.getUniformLocation(prog, "uMist");
      this.uTime = gl.getUniformLocation(prog, "uTime");
      this.uDrops = gl.getUniformLocation(prog, "uDrops[0]");
      this.uTrails = gl.getUniformLocation(prog, "uTrails[0]");
      this.uTrailAlpha = gl.getUniformLocation(prog, "uTrailAlpha[0]");
      this.uWipeZone = gl.getUniformLocation(prog, "uWipeZone");
      this.mode = "webgl";
      return true;
    } catch (_) {
      return false;
    }
  }

  init2D() {
    this.ctx = this.canvas.getContext("2d");
    this.mode = this.ctx ? "2d" : "none";
  }

  resize() {
    this.width = window.innerWidth;
    this.height = window.innerHeight;
    this.dpr = Math.min(window.devicePixelRatio || 1, this.isMobile ? 1.25 : 1.75);
    this.canvas.width = Math.max(1, Math.floor(this.width * this.dpr));
    this.canvas.height = Math.max(1, Math.floor(this.height * this.dpr));
    if (this.gl) {
      this.gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    }
  }

  spawnSprayBurst(originNormX, originNormY, count = 24) {
    const spreadX = this.isMobile ? 0.36 : 0.34;
    const spreadY = this.isMobile ? 0.28 : 0.30;
    for (let i = 0; i < count; i++) {
      if (this.drops.length >= this.maxDrops) {
        this.drops.shift();
      }
      const ang = Math.random() * Math.PI * 2;
      const dist = Math.pow(Math.random(), 0.62);
      const x = clamp(originNormX + Math.cos(ang) * dist * spreadX, 0.06, 0.94);
      const y = clamp(originNormY + Math.sin(ang) * dist * spreadY, 0.14, 0.88);
      const heavy = Math.random() < 0.32;
      const rad = (heavy ? 11 + Math.random() * 14 : 4.5 + Math.random() * 8.5) * (this.isMobile ? 0.82 : 1.0);
      this.drops.push({
        x,
        y, // WebGL normalized: 0 = bottom, 1 = top
        vx: (Math.random() - 0.5) * 0.008,
        vy: -(heavy ? 0.014 + Math.random() * 0.022 : 0.002 + Math.random() * 0.006),
        r: rad,
        targetR: rad,
        alpha: 0.01,
        targetAlpha: 0.78 + Math.random() * 0.22,
        heavy,
        trailCooldown: 0.08 + Math.random() * 0.14,
        wobblePhase: Math.random() * Math.PI * 2,
        wiped: false,
      });
    }
    this.mist = Math.min(1.0, this.mist + 0.58);
  }

  ensureHydrated(amount) {
    // Guarantees forward & reverse scrolling into Act D always displays rich sprayed droplets!
    const desired = Math.floor(this.maxDrops * clamp(amount, 0, 1));
    if (this.drops.length < desired) {
      this.spawnSprayBurst(0.50, 0.54, desired - this.drops.length);
    }
    this.mist = Math.max(this.mist, amount * 0.82);
  }

  clearAll(fast = false) {
    if (fast) {
      this.drops.length = 0;
      this.trails.length = 0;
      this.mist = 0;
      this.wipeZone = [1.2, -0.2, 0, 0];
      return;
    }
    for (const d of this.drops) d.targetAlpha = 0;
    this.mist *= 0.86;
  }

  wipeWithBlade(ax, ay, bx, by, vxNorm, vyNorm) {
    // ax,ay,bx,by in normalized WebGL coordinates (0..1, y=0 bottom)
    const abx = bx - ax;
    const aby = by - ay;
    const abLenSq = Math.max(abx * abx + aby * aby, 1e-5);
    const bladeRadius = this.isMobile ? 0.095 : 0.075;
    let wipedCount = 0;

    for (let i = this.drops.length - 1; i >= 0; i--) {
      const d = this.drops[i];
      const t = clamp(((d.x - ax) * abx + (d.y - ay) * aby) / abLenSq, 0, 1);
      const cx = ax + abx * t;
      const cy = ay + aby * t;
      const dist = Math.hypot(d.x - cx, d.y - cy);
      if (dist < bladeRadius) {
        // Push droplets ahead along squeegee blade direction, then peel & vanish cleanly!
        d.x += vxNorm * 0.35;
        d.y += vyNorm * 0.35 - 0.008;
        d.r *= 0.82;
        d.alpha *= 0.52;
        d.targetAlpha = 0;
        d.wiped = true;
        wipedCount++;
      }
    }
    for (const tr of this.trails) {
      const mx = (tr.x0 + tr.x1) * 0.5;
      const my = (tr.y0 + tr.y1) * 0.5;
      const t = clamp(((mx - ax) * abx + (my - ay) * aby) / abLenSq, 0, 1);
      if (Math.hypot(mx - (ax + abx * t), my - (ay + aby * t)) < bladeRadius * 1.25) {
        tr.alpha *= 0.35;
      }
    }
    return wipedCount;
  }

  update(dt, scrollDeltaNorm, actWaterPresence, wipeZoneParams) {
    if (wipeZoneParams) this.wipeZone = wipeZoneParams;
    const damp = Math.min(1, dt * 7.0);

    // Evaporate cleanly outside wet acts
    if (actWaterPresence <= 0.01) {
      this.mist = lerp(this.mist, 0, Math.min(1, dt * 4.5));
      for (const d of this.drops) d.targetAlpha = 0;
    } else {
      this.mist = lerp(this.mist, clamp(actWaterPresence * 0.85, 0, 0.9), Math.min(1, dt * 2.2));
    }

    for (let i = this.drops.length - 1; i >= 0; i--) {
      const d = this.drops[i];
      d.alpha = lerp(d.alpha, d.targetAlpha, damp);
      // Gravity slip + organic surface-tension wobble + direct scroll-inertia response!
      const slip = d.heavy ? 1.0 : 0.25;
      d.wobblePhase += dt * (2.5 + slip * 3.0);
      const prevX = d.x;
      const prevY = d.y;
      d.x += (d.vx + Math.sin(d.wobblePhase) * 0.004 * slip) * dt;
      // Scrolling down makes droplets glide downward across the glass naturally!
      d.y += (d.vy * (0.6 + 0.4 * Math.sin(d.wobblePhase * 0.7)) - scrollDeltaNorm * (0.42 + 0.38 * slip)) * dt;

      // Spawn wet sliding trail segment behind moving droplets
      const moved = Math.hypot(d.x - prevX, d.y - prevY);
      if (d.heavy && moved > 0.0005 && d.alpha > 0.25) {
        d.trailCooldown -= dt;
        if (d.trailCooldown <= 0) {
          d.trailCooldown = 0.09;
          if (this.trails.length >= this.maxTrails) this.trails.shift();
          this.trails.push({
            x0: prevX,
            y0: clamp(prevY + 0.025, 0, 1),
            x1: d.x,
            y1: d.y,
            alpha: 0.65,
          });
        }
      }

      if (d.alpha < 0.02 || d.r < 1.2 || d.y < -0.06 || d.y > 1.08) {
        this.drops.splice(i, 1);
      }
    }

    // Fade trails gently
    for (let i = this.trails.length - 1; i >= 0; i--) {
      this.trails[i].alpha -= dt * (actWaterPresence > 0.1 ? 0.18 : 0.9);
      if (this.trails[i].alpha <= 0.01) this.trails.splice(i, 1);
    }
  }

  render(timeSec) {
    if (this.mode === "none") return;
    const active = this.mist > 0.005 || this.drops.length > 0 || this.trails.length > 0;
    if (this.mode === "webgl") {
      const gl = this.gl;
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      if (!active) return;

      gl.useProgram(this.prog);
      gl.uniform2f(this.uRes, this.canvas.width, this.canvas.height);
      gl.uniform1f(this.uMist, this.mist);
      gl.uniform1f(this.uTime, timeSec);
      gl.uniform4f(this.uWipeZone, this.wipeZone[0], this.wipeZone[1], this.wipeZone[2], this.wipeZone[3]);

      this.dropArr.fill(0);
      const dn = Math.min(this.drops.length, 56);
      for (let i = 0; i < dn; i++) {
        const d = this.drops[i];
        this.dropArr[i * 4] = d.x;
        this.dropArr[i * 4 + 1] = d.y;
        this.dropArr[i * 4 + 2] = d.r * this.dpr;
        this.dropArr[i * 4 + 3] = d.alpha;
      }
      gl.uniform4fv(this.uDrops, this.dropArr);

      this.trailArr.fill(0);
      this.trailAlphaArr.fill(0);
      const tn = Math.min(this.trails.length, 28);
      for (let i = 0; i < tn; i++) {
        const tr = this.trails[i];
        this.trailArr[i * 4] = tr.x0;
        this.trailArr[i * 4 + 1] = tr.y0;
        this.trailArr[i * 4 + 2] = tr.x1;
        this.trailArr[i * 4 + 3] = tr.y1;
        this.trailAlphaArr[i] = tr.alpha;
      }
      gl.uniform4fv(this.uTrails, this.trailArr);
      gl.uniform1fv(this.uTrailAlpha, this.trailAlphaArr);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
    } else if (this.mode === "2d") {
      const ctx = this.ctx;
      ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
      if (!active) return;
      ctx.save();
      ctx.scale(this.dpr, this.dpr);
      for (const d of this.drops) {
        const px = d.x * this.width;
        const py = (1 - d.y) * this.height;
        const r = d.r;
        const g = ctx.createRadialGradient(px - r * 0.25, py - r * 0.3, r * 0.08, px, py, r);
        g.addColorStop(0, `rgba(255,255,255,${0.85 * d.alpha})`);
        g.addColorStop(0.4, `rgba(56,189,248,${0.18 * d.alpha})`);
        g.addColorStop(0.85, `rgba(14,165,233,${0.48 * d.alpha})`);
        g.addColorStop(1, `rgba(12,26,66,${0.65 * d.alpha})`);
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.ellipse(px, py, r, r * 1.18, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  }
}

/* ============================================================================
 * 3. MAIN LIVING DROP 3D EXPERIENCE CONTROLLER
 * ========================================================================== */
export async function mountLivingDropExperience(opts = {}) {
  const root = document.getElementById("z-living-drop-root");
  if (!root || root.dataset.mounted === "1") return null;

  const prefersReduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (prefersReduced) {
    root.classList.add("z-drop-reduced");
    return null;
  }

  const canvas3d = document.getElementById("z-drop-3d");
  const canvasWater = document.getElementById("z-drop-water");
  const bubbleEl = document.getElementById("z-drop-bubble");
  const bubbleTextEl = document.getElementById("z-drop-bubble-text");
  const hitboxEl = document.getElementById("z-drop-hitbox");
  const actLabelEl = document.getElementById("z-drop-act-label");
  const soundBtn = document.getElementById("z-drop-sound-btn");
  const toggleBtn = document.getElementById("z-drop-toggle-btn");
  if (!canvas3d || !canvasWater) return null;

  const isMobile = () => window.innerWidth < 768;
  const audio = new LivingDropAudio();

  // Initialize Three.js Studio Renderer
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      canvas: canvas3d,
      alpha: true,
      antialias: !isMobile(),
      powerPreference: "high-performance",
    });
  } catch (_) {
    root.classList.add("z-drop-reduced");
    return null;
  }

  root.dataset.mounted = "1";
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.24;
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.1, 60);
  camera.position.set(0, 0, 10.5);

  // Studio HDR Reflections via RoomEnvironment
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = envTex;
  scene.environmentIntensity = 1.15;

  // Zoiris Cinematic Lighting Rig (Key + Electric Aqua Rim + Royal Indigo Fill)
  scene.add(new THREE.HemisphereLight(0xe0f2fe, 0x161d3d, 1.35));

  const keyLight = new THREE.DirectionalLight(0xffffff, 2.35);
  keyLight.position.set(-4.5, 6.2, 7.5);
  scene.add(keyLight);

  const aquaRim = new THREE.DirectionalLight(0x38bdf8, 2.9);
  aquaRim.position.set(5.5, 3.8, -5.2);
  scene.add(aquaRim);

  const indigoFill = new THREE.PointLight(0x5b46e8, 12.0, 20, 1.5);
  indigoFill.position.set(-5.0, -2.5, 4.0);
  scene.add(indigoFill);

  const causticBounce = new THREE.PointLight(0x0ea5e9, 9.0, 16, 1.5);
  causticBounce.position.set(2.0, -4.5, 3.5);
  scene.add(causticBounce);

  // Load all 3 real GLB models in parallel
  const v = opts.version ? `?v=${encodeURIComponent(opts.version)}` : "";
  const loader = new GLTFLoader();
  const loadGLB = (url) =>
    new Promise((resolve, reject) => loader.load(url, resolve, undefined, reject));

  let dropGltf, bottleGltf, squeegeeGltf;
  try {
    [dropGltf, bottleGltf, squeegeeGltf] = await Promise.all([
      loadGLB(`/assets/models/zoiris-living-drop.glb${v}`),
      loadGLB(`/assets/models/zoiris-spray-bottle.glb${v}`),
      loadGLB(`/assets/models/zoiris-squeegee.glb${v}`),
    ]);
  } catch (err) {
    root.classList.add("z-drop-reduced");
    return null;
  }

  // Stage container
  const stageGroup = new THREE.Group();
  scene.add(stageGroup);

  const mascot = dropGltf.scene;
  const bottle = bottleGltf.scene;
  const squeegee = squeegeeGltf.scene;
  stageGroup.add(mascot);
  stageGroup.add(bottle);
  stageGroup.add(squeegee);

  // Resolve named articulated rig nodes
  const rig = {
    bodyGroup: mascot.getObjectByName("BodyGroup"),
    dropBody: mascot.getObjectByName("DropBody"),
    innerCore: mascot.getObjectByName("InnerCore"),
    faceGroup: mascot.getObjectByName("FaceGroup"),
    eyeL: mascot.getObjectByName("EyeLeft"),
    eyeR: mascot.getObjectByName("EyeRight"),
    pupilL: mascot.getObjectByName("PupilLeft"),
    pupilR: mascot.getObjectByName("PupilRight"),
    lidL: mascot.getObjectByName("EyelidLeft"),
    lidR: mascot.getObjectByName("EyelidRight"),
    browL: mascot.getObjectByName("BrowLeft"),
    browR: mascot.getObjectByName("BrowRight"),
    smileNorm: mascot.getObjectByName("SmileNormal"),
    smileExc: mascot.getObjectByName("SmileExcited"),
    cheekL: mascot.getObjectByName("CheekLeft"),
    cheekR: mascot.getObjectByName("CheekRight"),
    armLSh: mascot.getObjectByName("ArmLeftShoulder"),
    armLFore: mascot.getObjectByName("ArmLeftForearm"),
    handL: mascot.getObjectByName("HandLeft"),
    armRSh: mascot.getObjectByName("ArmRightShoulder"),
    armRFore: mascot.getObjectByName("ArmRightForearm"),
    handR: mascot.getObjectByName("HandRight"),
    orbitGroup: mascot.getObjectByName("OrbitGroup"),
    orbits: [0, 1, 2, 3, 4, 5].map((i) => mascot.getObjectByName(`OrbitDrop${i}`)).filter(Boolean),
    innerBubbles: [0, 1, 2, 3].map((i) => mascot.getObjectByName(`InnerBubble${i}`)).filter(Boolean),
    // Spray bottle nodes
    nozzleTip: bottle.getObjectByName("NozzleTip"),
    trigger: bottle.getObjectByName("SprayTrigger"),
    // Squeegee blade world-space projection markers
    bladeL: squeegee.getObjectByName("BladeLeft"),
    bladeR: squeegee.getObjectByName("BladeRight"),
  };

  // GPU Fluid Surface Wobble Shader Injection on DropBody (organic living water motion!)
  const fluidUniforms = {
    uTime: { value: 0 },
    uFlow: { value: 0 },
    uExcite: { value: 0 },
  };
  if (rig.dropBody && rig.dropBody.material) {
    const mat = rig.dropBody.material;
    mat.envMapIntensity = 1.65;
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.uTime = fluidUniforms.uTime;
      shader.uniforms.uFlow = fluidUniforms.uFlow;
      shader.uniforms.uExcite = fluidUniforms.uExcite;
      shader.vertexShader = shader.vertexShader.replace(
        "#include <common>",
        `#include <common>
         uniform float uTime;
         uniform float uFlow;
         uniform float uExcite;`
      );
      shader.vertexShader = shader.vertexShader.replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
         float tipW = smoothstep(-0.2, 1.35, transformed.y);
         float wave = sin(transformed.y * 3.4 - uTime * 3.1) * (0.016 + 0.025 * uExcite);
         float crownSway = sin(uTime * 2.2) * 0.045 * tipW * tipW;
         transformed.x += crownSway + wave * normal.x;
         transformed.z += cos(uTime * 1.9 + transformed.y * 2.0) * 0.024 * tipW + wave * normal.z;
         transformed.y += uFlow * 0.07 * tipW;`
      );
    };
    mat.needsUpdate = true;
  }

  // Ensure crisp real Zoiris logo color fidelity on spray bottle
  const logoObj = bottle.getObjectByName("BottleLabelLogo");
  if (logoObj && logoObj.material && logoObj.material.map) {
    logoObj.material.map.colorSpace = THREE.SRGBColorSpace;
    logoObj.material.map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    logoObj.material.polygonOffset = true;
    logoObj.material.polygonOffsetFactor = -2;
    logoObj.material.needsUpdate = true;
  }

  // Soft aqua caustic halo sprite beneath floating mascot (ensures dramatic studio readability on light & dark backgrounds!)
  const haloCanvas = document.createElement("canvas");
  haloCanvas.width = 128;
  haloCanvas.height = 128;
  const hctx = haloCanvas.getContext("2d");
  const hg = hctx.createRadialGradient(64, 64, 6, 64, 64, 62);
  hg.addColorStop(0, "rgba(56, 189, 248, 0.36)");
  hg.addColorStop(0.45, "rgba(75, 57, 184, 0.16)");
  hg.addColorStop(1, "rgba(19, 24, 48, 0.0)");
  hctx.fillStyle = hg;
  hctx.fillRect(0, 0, 128, 128);
  const haloTex = new THREE.CanvasTexture(haloCanvas);
  const haloSprite = new THREE.Sprite(
    new THREE.SpriteMaterial({ map: haloTex, transparent: true, depthWrite: false, opacity: 0.72 })
  );
  haloSprite.scale.set(3.4, 3.4, 1);
  haloSprite.position.set(0, -0.15, -1.1);
  mascot.add(haloSprite);

  // 3D Pressurized Spray Mist Particle Pool (Act D)
  const MIST_COUNT = isMobile() ? 80 : 150;
  const mistPositions = new Float32Array(MIST_COUNT * 3);
  const mistData = Array.from({ length: MIST_COUNT }, () => ({
    x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, life: 0, maxLife: 1,
  }));
  const mistGeo = new THREE.BufferGeometry();
  mistGeo.setAttribute("position", new THREE.BufferAttribute(mistPositions, 3));
  const mistMat = new THREE.PointsMaterial({
    color: 0xbae6fd,
    size: isMobile() ? 0.14 : 0.17,
    transparent: true,
    opacity: 0.85,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    map: haloTex,
  });
  const mistPoints = new THREE.Points(mistGeo, mistMat);
  mistPoints.frustumCulled = false;
  scene.add(mistPoints);

  // 3D Floating Interactive Water Bubbles & Shake-Off Droplets Pool
  const BUBBLE_COUNT = isMobile() ? 18 : 30;
  const bubbleGeo = new THREE.SphereGeometry(0.085, 14, 10);
  const bubbleMat = new THREE.MeshPhysicalMaterial({
    color: 0x7dd3fc,
    roughness: 0.04,
    metalness: 0.0,
    transmission: 0.78,
    ior: 1.333,
    clearcoat: 1.0,
    transparent: true,
    opacity: 0.85,
  });
  const bubblePool = Array.from({ length: BUBBLE_COUNT }, () => {
    const m = new THREE.Mesh(bubbleGeo, bubbleMat);
    m.visible = false;
    scene.add(m);
    return { mesh: m, vx: 0, vy: 0, vz: 0, life: 0, maxLife: 1, baseScale: 1 };
  });

  function emitSprayMist(worldOrigin, count = 48) {
    let spawned = 0;
    for (let i = 0; i < MIST_COUNT && spawned < count; i++) {
      const p = mistData[i];
      if (p.life <= 0) {
        p.x = worldOrigin.x + (Math.random() - 0.5) * 0.08;
        p.y = worldOrigin.y + (Math.random() - 0.5) * 0.08;
        p.z = worldOrigin.z;
        const spread = 1.65;
        p.vx = (Math.random() - 0.5) * spread * 2.2;
        p.vy = (Math.random() - 0.42) * spread * 1.9;
        p.vz = 6.5 + Math.random() * 5.2; // blasts directly toward camera lens!
        p.maxLife = 0.42 + Math.random() * 0.36;
        p.life = p.maxLife;
        spawned++;
      }
    }
  }

  function emitFloatingBubbles(worldOrigin, count = 10, radialShake = false) {
    let spawned = 0;
    for (let i = 0; i < BUBBLE_COUNT && spawned < count; i++) {
      const b = bubblePool[i];
      if (b.life <= 0) {
        const ang = Math.random() * Math.PI * 2;
        b.mesh.position.set(
          worldOrigin.x + Math.cos(ang) * 0.55,
          worldOrigin.y + (Math.random() - 0.3) * 0.65,
          worldOrigin.z + (Math.random() - 0.5) * 0.45
        );
        b.vx = Math.cos(ang) * (radialShake ? 2.8 + Math.random() * 1.8 : 0.65 + Math.random() * 0.55);
        b.vy = radialShake ? (Math.random() - 0.25) * 2.2 : 1.15 + Math.random() * 1.25;
        b.vz = (Math.random() - 0.5) * 1.2;
        b.baseScale = 0.55 + Math.random() * 1.05;
        b.maxLife = radialShake ? 0.72 + Math.random() * 0.35 : 1.15 + Math.random() * 0.65;
        b.life = b.maxLife;
        b.mesh.visible = true;
        spawned++;
      }
    }
  }

  // Screen Water Engine
  const waterEngine = new ScreenWaterEngine(canvasWater, isMobile());

  // Dynamic viewport world-span calculator at z=0
  let viewW = 10;
  let viewH = 6;
  function updateViewportSize() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    const dpr = Math.min(window.devicePixelRatio || 1, isMobile() ? 1.5 : 2.0);
    renderer.setPixelRatio(dpr);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    const vFov = THREE.MathUtils.degToRad(camera.fov);
    viewH = 2 * Math.tan(vFov * 0.5) * camera.position.z;
    viewW = viewH * camera.aspect;
    waterEngine.resize();
  }
  updateViewportSize();

  // State & Animation Controls
  const state = {
    progress: 0,
    prevProgress: 0,
    scrollVel: 0,
    act: "A",
    hidden: false,
    introProgress: 0,
    // Pointer look-at normalized [-1..1]
    pointerX: 0,
    pointerY: 0,
    smoothPtrX: 0,
    smoothPtrY: 0,
    isHovering: false,
    // Blink state
    blinkValue: 0,
    nextBlinkAt: 1.6,
    blinkTimer: 0,
    // Interactive reactions
    clickCount: 0,
    bounceAmp: 0,
    spinAngle: 0,
    shakeAmp: 0,
    blushAmp: 0,
    customBubbleText: "",
    customBubbleUntil: 0,
    // Act trigger latches (support forward AND reverse scrolling cleanly!)
    spray1Fired: false,
    spray2Fired: false,
    squeegee1Sound: false,
    squeegee2Sound: false,
    prevBladeCenter: null,
  };

  // GSAP ScrollTrigger — pure read-only progress sync (ZERO scroll hijacking!)
  const scrollState = { p: 0 };
  const scrollTrig = ScrollTrigger.create({
    trigger: document.documentElement,
    start: "top top",
    end: "bottom bottom",
    scrub: 0.55,
    onUpdate: (self) => {
      scrollState.p = self.progress;
      state.scrollVel = clamp(self.getVelocity() / 2200, -1.6, 1.6);
    },
  });

  // Smooth intro glide on load
  gsap.to(state, { introProgress: 1, duration: 1.25, ease: "power3.out" });

  // Speech bubble helper
  const ACT_LABELS = {
    A: "Act 1 · Greeting",
    B: "Act 2 · Exploring Zoiris",
    C: "Act 3 · Zoiris Spray Bottle",
    D: "Act 4 · Spray the Screen",
    E: "Act 5 · Squeegee Polish",
  };

  function showReactionBubble(text, durSec = 2.0) {
    state.customBubbleText = text;
    state.customBubbleUntil = performance.now() * 0.001 + durSec;
  }

  // Interactive Click / Tap Handler (1st tap = cute reaction + bubbles; 2nd tap = 360 spin + droplet shake!)
  function triggerInteractiveTap() {
    state.clickCount += 1;
    const worldPos = new THREE.Vector3();
    mascot.getWorldPosition(worldPos);
    if (state.clickCount % 2 === 1) {
      // Cute excited bounce + blush + floating bubbles + optional "Hey!" chime
      gsap.killTweensOf(state, "bounceAmp,blushAmp");
      state.bounceAmp = 1.0;
      state.blushAmp = 1.0;
      gsap.to(state, { bounceAmp: 0, duration: 0.72, ease: "elastic.out(1.1, 0.45)" });
      gsap.to(state, { blushAmp: 0, duration: 1.6, ease: "power2.out" });
      emitFloatingBubbles(worldPos, 11, false);
      showReactionBubble(state.act === "E" ? "SPARKLING!" : "HEY!", 2.1);
      audio.playHey();
    } else {
      // Playful 360 spin + shake off sparkling water droplets!
      gsap.killTweensOf(state, "spinAngle,shakeAmp");
      state.spinAngle = 0;
      state.shakeAmp = 1.0;
      gsap.to(state, { spinAngle: Math.PI * 2, duration: 0.78, ease: "back.out(1.25)", onComplete: () => { state.spinAngle = 0; } });
      gsap.to(state, { shakeAmp: 0, duration: 0.85, ease: "power2.out" });
      emitFloatingBubbles(worldPos, 16, true);
      showReactionBubble("FRESH & CLEAN!", 2.1);
      audio.playBubblePop(140);
      setTimeout(() => audio.playBubblePop(320), 110);
    }
  }

  // Event Listeners (pointer, touch, audio toggle, hide/show toggle)
  const onPointerMove = (e) => {
    state.pointerX = clamp((e.clientX / Math.max(1, window.innerWidth)) * 2 - 1, -1, 1);
    state.pointerY = clamp(-(e.clientY / Math.max(1, window.innerHeight)) * 2 + 1, -1, 1);
  };
  window.addEventListener("pointermove", onPointerMove, { passive: true });

  if (hitboxEl) {
    hitboxEl.addEventListener("pointerenter", () => { state.isHovering = true; });
    hitboxEl.addEventListener("pointerleave", () => { state.isHovering = false; });
    hitboxEl.addEventListener("click", (e) => {
      e.preventDefault();
      triggerInteractiveTap();
    });
  }

  if (soundBtn) {
    soundBtn.addEventListener("click", () => {
      const next = !audio.enabled;
      audio.setEnabled(next);
      soundBtn.setAttribute("aria-pressed", next ? "true" : "false");
      soundBtn.dataset.sound = next ? "on" : "off";
      const lbl = soundBtn.querySelector(".z-drop-sound-txt");
      if (lbl) lbl.textContent = next ? "Sound On" : "Sound Off";
    });
  }

  if (toggleBtn) {
    toggleBtn.addEventListener("click", () => {
      state.hidden = !state.hidden;
      root.classList.toggle("z-drop-hidden", state.hidden);
      toggleBtn.setAttribute("aria-pressed", state.hidden ? "true" : "false");
      toggleBtn.textContent = state.hidden ? "Show Drop" : "Hide";
      if (state.hidden) {
        waterEngine.clearAll(true);
      }
    });
  }

  let resizeRaf = 0;
  const onResize = () => {
    if (resizeRaf) cancelAnimationFrame(resizeRaf);
    resizeRaf = requestAnimationFrame(() => {
      updateViewportSize();
      ScrollTrigger.refresh();
    });
  };
  window.addEventListener("resize", onResize, { passive: true });

  // Reusable projection vectors (zero per-frame GC churn!)
  const vHead = new THREE.Vector3();
  const vCenter = new THREE.Vector3();
  const vNozzle = new THREE.Vector3();
  const vBladeL = new THREE.Vector3();
  const vBladeR = new THREE.Vector3();

  // Compute target 5-act choreography poses purely as a deterministic function of scroll progress p in [0..1]
  function evaluateChoreography(p, t, mob) {
    const halfW = viewW * 0.5;
    const halfH = viewH * 0.5;
    const baseScale = mob ? 0.52 : clamp(viewW * 0.068, 0.72, 0.96);

    // Default neutral pose
    let mx = halfW * (mob ? 0.56 : 0.68);
    let my = halfH * (mob ? 0.24 : 0.08);
    let mz = 0;
    let mRotX = 0;
    let mRotY = -0.22;
    let mRotZ = 0;
    let mScale = baseScale;

    let smileExc = 0; // 0 = warm subtle smile, 1 = wide excited smile
    let browLift = 0;
    let waveAmt = 0;
    let reachAmt = 0;
    let holdBottleAmt = 0;
    let holdSqueegeeAmt = 0;
    let triggerPull = 0;
    let pointQuoteAmt = 0;

    // Bottle transform
    let bVis = false;
    let bx = halfW * 1.35;
    let by = -0.2;
    let bz = 0.6;
    let bRotX = 0;
    let bRotY = -0.45;
    let bRotZ = 0.12;
    let bScale = baseScale * 1.05;

    // Squeegee transform
    let sVis = false;
    let sx = -halfW * 1.3;
    let sy = 0.2;
    let sz = 1.6;
    let sRotX = 0;
    let sRotY = 0;
    let sRotZ = 0;
    let sScale = baseScale * 1.25;

    let act = "A";
    let showHeyBubble = false;
    let waterPresence = 0;
    let wipeZone = [1.25, -0.25, 0, 0];

    // ------------------------------------------------------------------
    // ACT A (0.00 - 0.14): THE GREETING — Float in, blink, wave, "HEY!"
    // ------------------------------------------------------------------
    if (p < 0.14) {
      act = "A";
      const u = range01(0.0, 0.14, p);
      const introOffset = (1 - state.introProgress) * (mob ? 1.8 : 2.6);
      mx = halfW * (mob ? 0.62 : 0.74) + introOffset;
      my = halfH * (mob ? 0.28 : 0.02) + Math.sin(u * Math.PI) * 0.18;
      mz = 0.25;
      mRotY = lerp(-0.28, -0.14, Math.sin(t * 0.9) * 0.5 + 0.5);
      waveAmt = (1 - smoothstep(0.68, 1.0, u)) * state.introProgress;
      smileExc = 0.28 * waveAmt;
      browLift = 0.25 * waveAmt;
      showHeyBubble = u < 0.85 && state.introProgress > 0.55;
      waterPresence = 0;
    }
    // ------------------------------------------------------------------
    // ACT B (0.14 - 0.42): FOLLOWING THE VISITOR — Curved drift, bank, look
    // ------------------------------------------------------------------
    else if (p < 0.42) {
      act = "B";
      const u = range01(0.14, 0.42, p);
      // Graceful S-curve gliding from right margin -> left margin -> right margin (never blocks center content!)
      const sideAmp = halfW * (mob ? 0.62 : 0.72);
      mx = Math.cos(u * Math.PI * 1.92) * sideAmp;
      my = lerp(halfH * 0.14, -halfH * 0.16, u) + Math.sin(u * Math.PI * 3.0) * (halfH * 0.16);
      mz = Math.sin(u * Math.PI * 2.0) * 0.45;
      // Bank naturally into horizontal travel direction
      const dxSign = -Math.sin(u * Math.PI * 1.92);
      mRotY = dxSign * 0.42 + Math.sin(t * 0.7) * 0.12;
      mRotZ = -dxSign * 0.16;
      mRotX = clamp(state.scrollVel * 0.14, -0.22, 0.22);
      smileExc = 0.15;
      waterPresence = 0;
    }
    // ------------------------------------------------------------------
    // ACT C (0.42 - 0.60): THE ZOIRIS SPRAY BOTTLE — Notice, reach, grab, aim!
    // ------------------------------------------------------------------
    else if (p < 0.60) {
      act = "C";
      const u = range01(0.42, 0.60, p);
      // Phase C1 (0.00-0.30): Mascot glides to center-left & looks right eagerly
      // Phase C2 (0.30-0.65): Zoiris spray bottle enters from right; mascot reaches & grabs it
      // Phase C3 (0.65-1.00): Mascot lifts bottle, turns to camera, aims nozzle with excited grin!
      const pNotice = smoothstep(0.0, 0.30, u);
      const pGrab = smoothstep(0.28, 0.66, u);
      const pPresent = smoothstep(0.62, 1.0, u);

      mx = lerp(halfW * (mob ? 0.56 : 0.64), mob ? -0.15 : -0.45, pNotice);
      mx = lerp(mx, 0.0, pPresent);
      my = lerp(-halfH * 0.10, -0.05, pNotice) + pPresent * 0.14;
      mz = lerp(0.1, 1.15, pPresent);
      mScale = baseScale * lerp(1.0, mob ? 1.14 : 1.16, pPresent);

      // Look right toward entering bottle, then pivot triumphantly toward visitor!
      mRotY = lerp(-0.18, 0.58, pNotice * (1 - pPresent)) + lerp(0, -0.10, pPresent);
      mRotZ = lerp(0, -0.08, pNotice * (1 - pPresent));
      reachAmt = pNotice * (1 - pGrab * 0.5);
      holdBottleAmt = pGrab;
      smileExc = lerp(0.2, 1.0, pPresent);
      browLift = lerp(0.15, 0.65, pPresent);

      // Spray bottle enters cleanly from right edge, locks into mascot's hands, then turns nozzle forward!
      bVis = u > 0.12;
      const enterT = smoothstep(0.12, 0.56, u);
      bx = lerp(halfW * 1.38, mx + (mob ? 0.56 : 0.86), enterT);
      bx = lerp(bx, mx + (mob ? 0.36 : 0.54), pPresent);
      by = lerp(0.45, my - 0.12, enterT) + pPresent * 0.14;
      bz = lerp(0.2, mz + 0.72, enterT) + pPresent * 0.45;
      // Rotate bottle so real Zoiris logo is gloriously visible to visitor as mascot presents it!
      bRotY = lerp(-0.75, -0.28, enterT);
      bRotY = lerp(bRotY, -0.16, pPresent);
      bRotX = lerp(0.10, -0.08, pPresent);
      bRotZ = lerp(0.22, 0.06, pPresent);
      bScale = mScale * 1.08;
      waterPresence = 0;
    }
    // ------------------------------------------------------------------
    // ACT D (0.60 - 0.78): SPRAY THE SCREEN — Double trigger squeeze + glass water!
    // ------------------------------------------------------------------
    else if (p < 0.78) {
      act = "D";
      const u = range01(0.60, 0.78, p);
      mx = lerp(0.0, mob ? -0.18 : -0.35, u);
      my = 0.08 + Math.sin(u * Math.PI * 2.0) * 0.12;
      mz = 1.25 + Math.sin(u * Math.PI) * 0.35;
      mScale = baseScale * (mob ? 1.16 : 1.18);

      // Two energetic spray pulses at u ≈ 0.22 and u ≈ 0.62!
      const s1 = Math.exp(-Math.pow((u - 0.24) / 0.08, 2));
      const s2 = Math.exp(-Math.pow((u - 0.64) / 0.08, 2));
      triggerPull = clamp(s1 + s2, 0, 1);

      // Slight joyful recoil backward when squeezing trigger!
      mz -= triggerPull * 0.22;
      mRotX = -0.06 - triggerPull * 0.10;
      mRotY = lerp(-0.14, 0.18, smoothstep(0.32, 0.66, u));
      mRotZ = triggerPull * 0.08;
      holdBottleAmt = 1.0;
      smileExc = 1.0;
      browLift = 0.55 + triggerPull * 0.35;

      // Bottle aimed right at camera lens (slightly angled to show real Zoiris logo AND nozzle!)
      bVis = true;
      bx = mx + (mob ? 0.36 : 0.52);
      by = my + 0.02 + triggerPull * 0.06;
      bz = mz + 0.96 - triggerPull * 0.08;
      bRotY = lerp(-0.22, 0.12, u);
      bRotX = -0.14 - triggerPull * 0.12;
      bRotZ = 0.05;
      bScale = mScale * 1.12;

      waterPresence = smoothstep(0.14, 0.72, u);
    }
    // ------------------------------------------------------------------
    // ACT E (0.78 - 1.00): WIPE THE SCREEN & CHEERFUL FINALE!
    // ------------------------------------------------------------------
    else {
      act = "E";
      const u = range01(0.78, 1.00, p);
      // Phase E1 (0.00-0.16): Notice wet glass, stow spray bottle, grab squeegee
      // Phase E2 (0.16-0.52): Pass 1 sweep RIGHT -> LEFT wiping upper-middle glass!
      // Phase E3 (0.52-0.82): Pass 2 sweep LEFT -> RIGHT wiping lower-middle glass!
      // Phase E4 (0.82-1.00): Crystal-clean finish! Cheerful wave & point toward #quote!
      const pStow = smoothstep(0.0, 0.16, u);
      const pSweep1 = smoothstep(0.16, 0.50, u);
      const pSweep2 = smoothstep(0.50, 0.80, u);
      const pFinale = smoothstep(0.80, 1.00, u);

      // Bottle smoothly glides off left/down while squeegee enters
      bVis = u < 0.18;
      bx = lerp(-0.35 + 0.52, -halfW * 1.35, pStow);
      by = lerp(0.08, -halfH * 0.85, pStow);
      bz = 0.6;
      bRotZ = pStow * 0.8;
      bScale = baseScale * (1 - pStow * 0.35);

      const sweepSpan = halfW * (mob ? 0.54 : 0.72);
      if (mob) mScale = baseScale * 0.90;
      if (u < 0.16) {
        mx = lerp(mob ? -0.18 : -0.35, sweepSpan, pStow);
        my = lerp(0.08, halfH * 0.24, pStow);
        mz = lerp(1.2, 1.0, pStow);
        mRotY = lerp(0.15, -0.35, pStow);
        holdSqueegeeAmt = pStow;
        browLift = 0.5 * pStow;
      } else if (u < 0.50) {
        // Sweeping RIGHT -> LEFT across upper-middle viewport!
        mx = lerp(sweepSpan, -sweepSpan, pSweep1);
        my = halfH * 0.22 + Math.sin(pSweep1 * Math.PI) * 0.28;
        mz = 1.05;
        mRotY = -0.32;
        mRotZ = 0.16;
        holdSqueegeeAmt = 1.0;
        smileExc = 0.75;
      } else if (u < 0.80) {
        // Sweeping LEFT -> RIGHT across lower-middle viewport!
        mx = lerp(-sweepSpan, sweepSpan, pSweep2);
        my = -halfH * 0.14 - Math.sin(pSweep2 * Math.PI) * 0.22;
        mz = 1.05;
        mRotY = 0.32;
        mRotZ = -0.16;
        holdSqueegeeAmt = 1.0;
        smileExc = 0.90;
      } else {
        // Cheerful Finale: Settles gracefully on right side pointing down/left toward #quote CTA!
        mx = lerp(sweepSpan, halfW * (mob ? 0.44 : 0.66), pFinale);
        my = lerp(-halfH * 0.14, mob ? halfH * 0.22 : -halfH * 0.04, pFinale);
        mz = lerp(1.05, 0.35, pFinale);
        mRotY = lerp(0.32, -0.26, pFinale);
        mRotZ = lerp(-0.16, 0.06, pFinale);
        holdSqueegeeAmt = 1 - pFinale;
        waveAmt = pFinale * 0.85;
        pointQuoteAmt = pFinale;
        smileExc = 1.0;
        browLift = 0.45 * pFinale;
      }

      // Squeegee pressed crisply near the glass screen (z ≈ 2.25) ahead of the mascot!
      sVis = u > 0.05 && u < 0.92;
      const sAppear = smoothstep(0.05, 0.16, u) * (1 - smoothstep(0.80, 0.92, u));
      sx = mx + (u < 0.50 ? -0.34 : 0.34) * (1 - pFinale);
      sy = my + 0.10;
      sz = mz + 1.25;
      sRotZ = u < 0.50 ? 0.34 : -0.34;
      sRotX = -0.16;
      sRotY = u < 0.50 ? -0.18 : 0.18;
      sScale = baseScale * (mob ? 1.18 : 1.38) * Math.max(0.01, sAppear);

      // Update dry-glass wipe shader progress seamlessly (works BOTH forward & backward!)
      const pass1Edge = lerp(1.15, -0.15, pSweep1);
      const pass2Edge = lerp(-0.15, 1.15, pSweep2);
      const activeWipe = smoothstep(0.14, 0.22, u);
      const bladeGlow = (u > 0.16 && u < 0.80) ? 1.0 : 0.0;
      wipeZone = [pass1Edge, pass2Edge, activeWipe, bladeGlow];
      waterPresence = clamp(1.0 - smoothstep(0.32, 0.84, u), 0, 1);
    }

    return {
      act, mx, my, mz, mRotX, mRotY, mRotZ, mScale,
      smileExc, browLift, waveAmt, reachAmt, holdBottleAmt, holdSqueegeeAmt, triggerPull, pointQuoteAmt,
      bVis, bx, by, bz, bRotX, bRotY, bRotZ, bScale,
      sVis, sx, sy, sz, sRotX, sRotY, sRotZ, sScale,
      showHeyBubble, waterPresence, wipeZone,
    };
  }

  // Main 60fps Studio Animation Loop (automatically pauses when tab hidden!)
  let rafId = 0;
  let lastNow = performance.now();

  function tick(now) {
    rafId = requestAnimationFrame(tick);
    if (document.hidden || state.hidden) {
      lastNow = now;
      return;
    }

    const dt = Math.min(0.05, (now - lastNow) * 0.001);
    lastNow = now;
    const t = now * 0.001;
    const mob = isMobile();

    // Smooth scroll progress & delta for fluid physics
    state.prevProgress = state.progress;
    state.progress = lerp(state.progress, scrollState.p, Math.min(1, dt * 11));
    state.scrollVel = lerp(state.scrollVel, 0, Math.min(1, dt * 5));
    const scrollDelta = state.progress - state.prevProgress;

    // Smooth pointer look-at
    state.smoothPtrX = lerp(state.smoothPtrX, state.pointerX, Math.min(1, dt * 7));
    state.smoothPtrY = lerp(state.smoothPtrY, state.pointerY, Math.min(1, dt * 7));

    // Natural automatic blinking (every 2.8 - 5.2s)
    state.blinkTimer += dt;
    if (state.blinkTimer >= state.nextBlinkAt) {
      state.blinkTimer = 0;
      state.nextBlinkAt = 2.6 + Math.random() * 2.8;
      gsap.killTweensOf(state, "blinkValue");
      gsap.timeline()
        .to(state, { blinkValue: 1, duration: 0.065, ease: "power2.in" })
        .to(state, { blinkValue: 0, duration: 0.11, ease: "power2.out" });
    }

    const pose = evaluateChoreography(state.progress, t, mob);
    if (pose.act !== state.act) {
      state.act = pose.act;
      if (actLabelEl) actLabelEl.textContent = ACT_LABELS[pose.act] || "";
    }

    // --- Trigger Spray Pulses & Reverse-Scroll Re-hydration (Act D) ---
    if (pose.act === "D") {
      const u = range01(0.60, 0.78, state.progress);
      if (u > 0.18 && !state.spray1Fired) {
        state.spray1Fired = true;
        if (rig.nozzleTip) {
          rig.nozzleTip.getWorldPosition(vNozzle);
          emitSprayMist(vNozzle, mob ? 32 : 58);
        }
        waterEngine.spawnSprayBurst(0.50, 0.56, mob ? 16 : 26);
        audio.playSprayBurst();
      }
      if (u > 0.58 && !state.spray2Fired) {
        state.spray2Fired = true;
        if (rig.nozzleTip) {
          rig.nozzleTip.getWorldPosition(vNozzle);
          emitSprayMist(vNozzle, mob ? 34 : 62);
        }
        waterEngine.spawnSprayBurst(0.48, 0.44, mob ? 16 : 26);
        audio.playSprayBurst();
      }
      // If user scrolls backward from E -> D, re-arm droplets gracefully!
      if (scrollDelta < -0.0004) {
        waterEngine.ensureHydrated(pose.waterPresence);
      }
      if (u < 0.12) {
        state.spray1Fired = false;
        state.spray2Fired = false;
      }
    } else if (state.progress < 0.58) {
      state.spray1Fired = false;
      state.spray2Fired = false;
      state.squeegee1Sound = false;
      state.squeegee2Sound = false;
    }

    // --- Reverse-scroll into early Act E re-hydrates glass so wiping works repeatedly! ---
    if (pose.act === "E") {
      const u = range01(0.78, 1.00, state.progress);
      if (u < 0.22 && waterEngine.drops.length < (mob ? 12 : 20)) {
        waterEngine.ensureHydrated(0.85);
      }
      if (u > 0.20 && !state.squeegee1Sound) {
        state.squeegee1Sound = true;
        audio.playSqueegeeGlide();
      }
      if (u > 0.54 && !state.squeegee2Sound) {
        state.squeegee2Sound = true;
        audio.playSqueegeeGlide();
      }
      if (u < 0.14) {
        state.squeegee1Sound = false;
        state.squeegee2Sound = false;
      }
    }

    // --- Apply Multi-Harmonic Idle Float + Bounce + Shake to Mascot ---
    const floatY = Math.sin(t * 2.15) * 0.14 + Math.cos(t * 1.1) * 0.05;
    const floatX = Math.sin(t * 1.35) * 0.06;
    const bounceY = Math.sin(state.bounceAmp * Math.PI) * 0.42;
    const shakeX = Math.sin(t * 42.0) * 0.12 * state.shakeAmp;
    const shakeRotZ = Math.cos(t * 38.0) * 0.22 * state.shakeAmp;

    mascot.position.set(pose.mx + floatX + shakeX, pose.my + floatY + bounceY, pose.mz);
    mascot.rotation.set(
      pose.mRotX - state.smoothPtrY * 0.12,
      pose.mRotY + state.smoothPtrX * 0.18 + state.spinAngle,
      pose.mRotZ + shakeRotZ + Math.sin(t * 1.7) * 0.035
    );

    // Organic buoyant squash & stretch
    const sq = 1.0 + Math.sin(t * 2.15 - 0.6) * 0.028 + state.bounceAmp * 0.09 - Math.abs(state.scrollVel) * 0.035;
    const invSq = 1.0 / Math.sqrt(Math.max(0.75, sq));
    mascot.scale.set(pose.mScale * invSq, pose.mScale * sq, pose.mScale * invSq);

    // Update GPU fluid shader uniforms
    fluidUniforms.uTime.value = t;
    fluidUniforms.uFlow.value = clamp(state.scrollVel, -1.2, 1.2);
    fluidUniforms.uExcite.value = clamp(pose.smileExc + state.bounceAmp + state.shakeAmp, 0, 1.6);

    // --- Animate Facial Expressions (Eyes, Pupils, Eyelids, Brows, Smiles, Blush) ---
    if (rig.pupilL && rig.pupilR) {
      const lx = clamp(state.smoothPtrX * 0.032, -0.038, 0.038);
      const ly = clamp(state.smoothPtrY * 0.032, -0.036, 0.036);
      rig.pupilL.position.set(lx, ly, 0);
      rig.pupilR.position.set(lx, ly, 0);
    }
    if (rig.lidL && rig.lidR) {
      const lidSy = Math.max(0.01, state.blinkValue * 1.06);
      rig.lidL.scale.set(1, lidSy, 1);
      rig.lidR.scale.set(1, lidSy, 1);
      rig.lidL.visible = state.blinkValue > 0.03;
      rig.lidR.visible = state.blinkValue > 0.03;
    }
    if (rig.browL && rig.browR) {
      const bl = pose.browLift * 0.08 + state.bounceAmp * 0.06;
      rig.browL.position.y = 0.34 + bl;
      rig.browR.position.y = 0.34 + bl;
      rig.browL.rotation.z = 0.08 + bl * 1.4;
      rig.browR.rotation.z = -0.08 - bl * 1.4;
    }
    if (rig.smileNorm && rig.smileExc) {
      const exc = clamp(pose.smileExc + state.bounceAmp * 0.85, 0, 1);
      const sN = Math.max(0.001, 1 - exc);
      const sE = Math.max(0.001, exc);
      rig.smileNorm.scale.set(sN, sN, sN);
      rig.smileExc.scale.set(sE, sE, sE);
      rig.smileNorm.visible = sN > 0.05;
      rig.smileExc.visible = sE > 0.05;
    }
    if (rig.cheekL && rig.cheekR && rig.cheekL.material) {
      const blush = 0.24 + clamp(state.blushAmp * 0.52 + pose.smileExc * 0.22 + (state.isHovering ? 0.16 : 0), 0, 0.72);
      rig.cheekL.material.opacity = blush;
      rig.cheekR.material.opacity = blush;
    }

    // --- Animate Integrated Liquid Arms (Idle, Wave, Reach, Hold Bottle, Squeeze Trigger, Wipe, Point) ---
    if (rig.armRSh && rig.armRFore && rig.armLSh && rig.armLFore) {
      // Base gentle floating arms
      let rShZ = 0.12 + Math.sin(t * 2.2) * 0.08;
      let rShX = -0.10;
      let rForeZ = 0.08;
      let lShZ = -0.12 - Math.sin(t * 2.2 + 0.5) * 0.08;
      let lShX = -0.10;
      let lForeZ = -0.08;

      // Wave right hand warmly!
      if (pose.waveAmt > 0.01) {
        const wOsc = Math.sin(t * 8.2) * 0.42;
        rShZ = lerp(rShZ, 1.32 + wOsc * 0.35, pose.waveAmt);
        rShX = lerp(rShX, -0.35, pose.waveAmt);
        rForeZ = lerp(rForeZ, 0.65 + wOsc, pose.waveAmt);
      }

      // Reach out toward spray bottle
      if (pose.reachAmt > 0.01) {
        rShZ = lerp(rShZ, 0.52, pose.reachAmt);
        rShX = lerp(rShX, -0.68, pose.reachAmt);
        lShZ = lerp(lShZ, -0.35, pose.reachAmt);
        lShX = lerp(lShX, -0.52, pose.reachAmt);
      }

      // Hold spray bottle & squeeze trigger (both compact liquid arms wrap inward cleanly around bottle & trigger!)
      if (pose.holdBottleAmt > 0.01) {
        const squeezeKick = pose.triggerPull * 0.24;
        rShZ = lerp(rShZ, 0.22 + squeezeKick * 0.25, pose.holdBottleAmt);
        rShX = lerp(rShX, -0.58 - squeezeKick * 0.4, pose.holdBottleAmt);
        rForeZ = lerp(rForeZ, -0.95 - squeezeKick * 0.5, pose.holdBottleAmt);
        lShZ = lerp(lShZ, 0.35, pose.holdBottleAmt);
        lShX = lerp(lShX, -0.68, pose.holdBottleAmt);
        lForeZ = lerp(lForeZ, 1.05, pose.holdBottleAmt);
      }

      // Hold & sweep squeegee across screen!
      if (pose.holdSqueegeeAmt > 0.01) {
        rShZ = lerp(rShZ, 0.48, pose.holdSqueegeeAmt);
        rShX = lerp(rShX, -0.78, pose.holdSqueegeeAmt);
        rForeZ = lerp(rForeZ, -0.55, pose.holdSqueegeeAmt);
        lShZ = lerp(lShZ, 0.20, pose.holdSqueegeeAmt);
        lShX = lerp(lShX, -0.42, pose.holdSqueegeeAmt);
        lForeZ = lerp(lForeZ, 0.45, pose.holdSqueegeeAmt);
      }

      // Finale gesture pointing left/down toward Zoiris quote button!
      if (pose.pointQuoteAmt > 0.01) {
        lShZ = lerp(lShZ, -0.62 - Math.sin(t * 4.2) * 0.10, pose.pointQuoteAmt);
        lShX = lerp(lShX, -0.48, pose.pointQuoteAmt);
        lForeZ = lerp(lForeZ, -0.25, pose.pointQuoteAmt);
      }

      rig.armRSh.rotation.set(rShX, 0, rShZ);
      rig.armRFore.rotation.set(0, 0, rForeZ);
      rig.armLSh.rotation.set(lShX, 0, lShZ);
      rig.armLFore.rotation.set(0, 0, lForeZ);
    }

    // --- Orbiting Micro-Droplets & Internal Suspended Bubbles ---
    if (rig.orbitGroup) {
      rig.orbitGroup.rotation.y = t * 0.45;
      rig.orbitGroup.rotation.z = Math.sin(t * 0.65) * 0.12;
      for (let i = 0; i < rig.orbits.length; i++) {
        rig.orbits[i].position.y += Math.sin(t * 2.6 + i * 1.4) * 0.0028;
      }
    }
    for (let i = 0; i < rig.innerBubbles.length; i++) {
      const ib = rig.innerBubbles[i];
      ib.position.y += Math.sin(t * 1.9 + i * 2.1) * 0.0012;
    }

    // --- Spray Bottle & Hinged Trigger ---
    bottle.visible = pose.bVis;
    if (pose.bVis) {
      bottle.position.set(pose.bx + floatX * 0.7, pose.by + floatY * 0.8, pose.bz);
      bottle.rotation.set(pose.bRotX, pose.bRotY, pose.bRotZ);
      bottle.scale.setScalar(pose.bScale);
      if (rig.trigger) {
        rig.trigger.rotation.x = -pose.triggerPull * 0.56;
      }
    }

    // --- Squeegee & Real-Time Screen-Space Blade Water Wiping! ---
    squeegee.visible = pose.sVis;
    if (pose.sVis) {
      squeegee.position.set(pose.sx, pose.sy + floatY * 0.4, pose.sz);
      squeegee.rotation.set(pose.sRotX, pose.sRotY, pose.sRotZ);
      squeegee.scale.setScalar(pose.sScale);
      squeegee.updateMatrixWorld(true);

      if (rig.bladeL && rig.bladeR && pose.act === "E") {
        rig.bladeL.getWorldPosition(vBladeL).project(camera);
        rig.bladeR.getWorldPosition(vBladeR).project(camera);
        const ax = vBladeL.x * 0.5 + 0.5;
        const ay = vBladeL.y * 0.5 + 0.5;
        const bx = vBladeR.x * 0.5 + 0.5;
        const by = vBladeR.y * 0.5 + 0.5;
        const cx = (ax + bx) * 0.5;
        const cy = (ay + by) * 0.5;
        const vx = state.prevBladeCenter ? cx - state.prevBladeCenter[0] : 0;
        const vy = state.prevBladeCenter ? cy - state.prevBladeCenter[1] : 0;
        state.prevBladeCenter = [cx, cy];
        const wiped = waterEngine.wipeWithBlade(ax, ay, bx, by, vx, vy);
        if (wiped > 0 && Math.random() < 0.35) {
          const wp = new THREE.Vector3();
          squeegee.getWorldPosition(wp);
          emitFloatingBubbles(wp, 2, false);
        }
      }
    } else {
      state.prevBladeCenter = null;
    }

    // --- Update 3D Spray Mist Particles ---
    let anyMist = false;
    for (let i = 0; i < MIST_COUNT; i++) {
      const p = mistData[i];
      if (p.life > 0) {
        p.life -= dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        p.z += p.vz * dt;
        p.vy -= 1.2 * dt;
        mistPositions[i * 3] = p.x;
        mistPositions[i * 3 + 1] = p.y;
        mistPositions[i * 3 + 2] = p.z;
        anyMist = true;
      } else {
        mistPositions[i * 3] = 0;
        mistPositions[i * 3 + 1] = 0;
        mistPositions[i * 3 + 2] = 999;
      }
    }
    mistGeo.attributes.position.needsUpdate = true;
    mistPoints.visible = anyMist;

    // --- Update 3D Floating Bubbles ---
    for (let i = 0; i < BUBBLE_COUNT; i++) {
      const b = bubblePool[i];
      if (b.life > 0) {
        b.life -= dt;
        b.mesh.position.x += b.vx * dt;
        b.mesh.position.y += b.vy * dt;
        b.mesh.position.z += b.vz * dt;
        b.vx *= 0.96;
        const frac = clamp(b.life / b.maxLife, 0, 1);
        const s = b.baseScale * Math.sin(frac * Math.PI);
        b.mesh.scale.setScalar(Math.max(0.01, s));
        if (b.life <= 0) b.mesh.visible = false;
      }
    }

    // --- Update & Render Screen-Water Glass Physics ---
    waterEngine.update(dt, scrollDelta * 26.0, pose.waterPresence, pose.wipeZone);
    waterEngine.render(t);

    // --- Render 3D Scene ---
    renderer.render(scene, camera);

    // --- Sync Targeted Hitbox & Sculpted "HEY!" Glass Speech Bubble to Exact 2D Projected Anchor ---
    mascot.updateMatrixWorld(true);
    mascot.getWorldPosition(vCenter).project(camera);
    const screenX = (vCenter.x * 0.5 + 0.5) * window.innerWidth;
    const screenY = (-vCenter.y * 0.5 + 0.5) * window.innerHeight;

    if (hitboxEl) {
      hitboxEl.style.transform = `translate3d(${(screenX - 60).toFixed(1)}px, ${(screenY - 68).toFixed(1)}px, 0)`;
    }

    if (bubbleEl && bubbleTextEl) {
      const customActive = t < state.customBubbleUntil && state.customBubbleText;
      const showB = customActive || pose.showHeyBubble;
      if (showB) {
        const txt = customActive ? state.customBubbleText : "HEY!";
        if (bubbleTextEl.textContent !== txt) bubbleTextEl.textContent = txt;
        vHead.copy(mascot.position).add(new THREE.Vector3(mob ? -0.58 : -0.95, mob ? 0.96 : 1.18, 0.25));
        vHead.project(camera);
        const bxPx = clamp((vHead.x * 0.5 + 0.5) * window.innerWidth, 74, window.innerWidth - 78);
        const byPx = clamp((-vHead.y * 0.5 + 0.5) * window.innerHeight, 78, window.innerHeight - 96);
        bubbleEl.style.transform = `translate3d(${bxPx.toFixed(1)}px, ${byPx.toFixed(1)}px, 0) translate(-50%, -50%)`;
        bubbleEl.classList.add("is-visible");
      } else {
        bubbleEl.classList.remove("is-visible");
      }
    }
  }

  rafId = requestAnimationFrame(tick);
  root.classList.add("is-ready");

  // Expose structured inspection & test API (for automated 15-point QC & reference verification)
  const api = {
    version: "1.0.0",
    getState: () => ({
      mounted: true,
      act: state.act,
      progress: Number(state.progress.toFixed(4)),
      hidden: state.hidden,
      audioEnabled: audio.enabled,
      clickCount: state.clickCount,
      waterMode: waterEngine.mode,
      activeDroplets: waterEngine.drops.length,
      activeTrails: waterEngine.trails.length,
      mist: Number(waterEngine.mist.toFixed(3)),
      modelsLoaded: {
        drop: !!rig.dropBody,
        bottle: !!rig.nozzleTip && !!rig.trigger,
        squeegee: !!rig.bladeL && !!rig.bladeR,
      },
      animationsAvailable: [
        "idleFloat", "eyeBlink", "smileMorph", "lookAtVisitor", "waveHand",
        "floatDownward", "rotateBody", "reachForObject", "grabSprayBottle",
        "squeezeTrigger", "sprayWater", "reactExcitedly", "wipeScreen", "shakeOffDroplets",
      ],
    }),
    triggerTap: triggerInteractiveTap,
    setProgressForTest: (p) => {
      scrollState.p = clamp(p, 0, 1);
      state.progress = scrollState.p;
    },
    destroy: () => {
      cancelAnimationFrame(rafId);
      scrollTrig.kill();
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("resize", onResize);
      renderer.dispose();
    },
  };
  window.__zoirisLivingDrop = api;
  return api;
}
