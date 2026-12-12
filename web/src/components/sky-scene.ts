/**
 * The sky as a 3D instrument (three.js), loaded after the page shows. The zodiac lies flat as a
 * band of twelve rashis and 27 nakshatras with the Lagna (east) on the left, like the drawn wheel;
 * the far half of the band is the sky above the horizon. The Earth is at the centre and each
 * graha stands where it really is: in the direction of its exact longitude, at its real distance
 * (on a log scale: the Moon close by, Saturn near the band) and at its real height above or below
 * the Sun's path (exaggerated three times to be seen). Rahu and Ketu, the Moon's nodes, sit on the
 * Moon's orbit.
 *
 * Drag to turn it (on a phone, sideways: up and down still scrolls the page); it settles back
 * with the east on the left. Tap a graha to read it. It draws only while something moves.
 */
import * as THREE from "three";

import type { SkyBody } from "@/components/sky-instrument";

const SAFFRON = new THREE.Color("#ff9a3c");
const KUMKUM = new THREE.Color("#e8356d");
const IVORY = new THREE.Color("#f5ede1");

/**
 * Surface maps of the seven bodies (Solar System Scope, CC BY 4.0, from NASA mission data; see
 * the credits page). Rahu and Ketu are not bodies but the Moon's nodes, the points where
 * eclipses happen, so they are drawn as dark eclipse points with a glowing rim.
 */
const SURFACE: Record<string, { map: string; size: number }> = {
  Sun: { map: "/textures/sun.jpg", size: 0.078 },
  Moon: { map: "/textures/moon.jpg", size: 0.055 },
  Mars: { map: "/textures/mars.jpg", size: 0.05 },
  Mercury: { map: "/textures/mercury.jpg", size: 0.045 },
  Jupiter: { map: "/textures/jupiter.jpg", size: 0.068 },
  Venus: { map: "/textures/venus.jpg", size: 0.054 },
  Saturn: { map: "/textures/saturn.jpg", size: 0.06 },
};

/** Traditional colours of the grahas, kept light enough to glow on black. */
const GRAHA_COLOUR: Record<string, string> = {
  Sun: "#ffb347", Moon: "#f3efe6", Mars: "#ff5a4f", Mercury: "#7fe0a0", Jupiter: "#ffd36b",
  Venus: "#ffd9f0", Saturn: "#9a8cff", Rahu: "#b6a9c9", Ketu: "#c9a990",
};
const GRAHA_SHORT: Record<string, string> = {
  Sun: "सू", Moon: "चं", Mars: "मं", Mercury: "बु", Jupiter: "गु",
  Venus: "शु", Saturn: "श", Rahu: "रा", Ketu: "के",
};
const RASHI_DEVA = ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुम्भ", "मीन"];
const RASHI_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];

const R_RASHI_OUT = 1.2;
const R_RASHI_IN = 1.0;
const R_NAK_OUT = 0.98;
const R_NAK_IN = 0.9;
const R_PLANET = 0.7;
/** Distances (km) mapped to radii on a log scale: the Moon's nearest just outside the Earth's
 * glow, Saturn's farthest just inside the nakshatra band. */
const R_NEAR = 0.2;
const R_FAR = 0.84;
const KM_NEAR = 356_000;
const KM_FAR = 1_660_000_000;
const PLANE_Y = 0.07; // the Sun's path through the Earth's centre
const LAT_EXAGGERATION = 3;

function radiusFor(km: number): number {
  const t = Math.log(km / KM_NEAR) / Math.log(KM_FAR / KM_NEAR);
  return R_NEAR + (R_FAR - R_NEAR) * Math.min(1, Math.max(0, t));
}

const rad = (deg: number) => (deg * Math.PI) / 180;

/** A point on the flat zodiac for longitude ``lon`` on a dial drawn for a Lagna at 0 Aries. */
function onDial(lon: number, r: number, y = 0): THREE.Vector3 {
  const t = rad(180 + lon);
  return new THREE.Vector3(r * Math.cos(t), y, -r * Math.sin(t));
}

function flatRing(r1: number, r2: number, fromLon: number, span: number, material: THREE.Material): THREE.Mesh {
  const geometry = new THREE.RingGeometry(r1, r2, Math.max(4, Math.ceil(span / 3)), 1, rad(180 + fromLon), rad(span));
  geometry.rotateX(-Math.PI / 2);
  return new THREE.Mesh(geometry, material);
}

function circle(r: number, colour: THREE.Color, opacity: number, segments = 160): THREE.LineLoop {
  const points = Array.from({ length: segments }, (_, i) => {
    const t = (i / segments) * Math.PI * 2;
    return new THREE.Vector3(r * Math.cos(t), 0, r * Math.sin(t));
  });
  return new THREE.LineLoop(
    new THREE.BufferGeometry().setFromPoints(points),
    new THREE.LineBasicMaterial({ color: colour, transparent: true, opacity }),
  );
}

/** A soft round glow, for additive sprites. */
function glowTexture(): THREE.Texture {
  const c = document.createElement("canvas");
  c.width = c.height = 128;
  const g = c.getContext("2d")!;
  const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grad.addColorStop(0, "rgba(255,255,255,1)");
  grad.addColorStop(0.18, "rgba(255,255,255,0.55)");
  grad.addColorStop(0.5, "rgba(255,255,255,0.12)");
  grad.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = grad;
  g.fillRect(0, 0, 128, 128);
  const texture = new THREE.CanvasTexture(c);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

/** Text drawn into a sprite; ``height`` is its height in scene units. */
function textSprite(
  lines: { text: string; font: string; colour: string; size: number }[],
  height: number,
): THREE.Sprite {
  const scale = 2;
  const c = document.createElement("canvas");
  const g = c.getContext("2d")!;
  const total = lines.reduce((s, l) => s + l.size * 1.25, 0);
  let width = 0;
  for (const l of lines) {
    g.font = `${l.size}px ${l.font}`;
    width = Math.max(width, g.measureText(l.text).width);
  }
  c.width = Math.ceil((width + 12) * scale);
  c.height = Math.ceil(total * scale);
  g.scale(scale, scale);
  g.textAlign = "center";
  g.textBaseline = "middle";
  let y = 0;
  for (const l of lines) {
    g.font = `${l.size}px ${l.font}`;
    g.fillStyle = l.colour;
    g.fillText(l.text, (width + 12) / 2, y + (l.size * 1.25) / 2);
    y += l.size * 1.25;
  }
  const texture = new THREE.CanvasTexture(c);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false }));
  sprite.scale.set((height * c.width) / c.height, height, 1);
  return sprite;
}

/** Where each graha stands: radius from the Earth and height off the Sun's path. Without
 * distances (an older answer from the server) they stand together on one ring, as before. */
function placements(bodies: readonly SkyBody[]): Map<string, { r: number; y: number }> {
  const moon = bodies.find((b) => b.name === "Moon");
  const moonR = moon?.distance_km ? radiusFor(moon.distance_km) : R_NEAR;
  const out = new Map<string, { r: number; y: number }>();
  const planets = bodies.filter((b) => b.name !== "Lagna").sort((a, b) => a.longitude - b.longitude);
  const real = planets.some((b) => b.distance_km);
  for (const b of planets) {
    if (!real) {
      out.set(b.name, { r: R_PLANET, y: 0.12 });
      continue;
    }
    const r = b.distance_km ? radiusFor(b.distance_km) : moonR;
    const lat = b.latitude ?? 0;
    out.set(b.name, { r, y: PLANE_Y + r * Math.tan(rad(lat * LAT_EXAGGERATION)) });
  }
  // two bodies drawn almost on top of each other (e.g. Mercury beside the Sun) are lifted apart
  const names = [...out.keys()];
  for (let i = 0; i < names.length; i++) {
    for (let j = 0; j < i; j++) {
      const a = bodies.find((b) => b.name === names[i])!, b = bodies.find((x) => x.name === names[j])!;
      const pa = out.get(a.name)!, pb = out.get(b.name)!;
      const va = onDial(a.longitude, pa.r, pa.y), vb = onDial(b.longitude, pb.r, pb.y);
      if (va.distanceTo(vb) < 0.1) out.set(a.name, { ...pa, y: pa.y + 0.11 });
    }
  }
  return out;
}

export interface SkyScene {
  setBodies(bodies: readonly SkyBody[]): void;
  setHighlight(englishSign: string | null): void;
  setSelected(name: string | null): void;
  dispose(): void;
}

interface Graha {
  group: THREE.Group;
  core: THREE.Object3D;
  glow: THREE.Sprite;
  /** The glow's size when not selected. */
  glowSize: number;
  hit: THREE.Mesh;
  stalk: THREE.Line;
  label: THREE.Sprite;
}

export async function createSkyScene(
  host: HTMLElement,
  {
    onPick,
    fonts,
    zoom = 1,
  }: {
    onPick: (name: string | null, how: "hover" | "tap") => void;
    fonts: { deva: string; sans: string };
    /** How close the camera comes on a wide stage (1: the band with its labels just fits). */
    zoom?: number;
  },
): Promise<SkyScene> {
  // Devanagari labels are drawn into textures, so the font must be there first.
  await Promise.all([
    document.fonts.load(`40px ${fonts.deva}`, "मेषसूचं"),
    document.fonts.load(`20px ${fonts.sans}`, "Aries"),
  ]).catch(() => undefined);

  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.domElement.style.touchAction = "pan-y";
  // absolutely placed, so its pixel size never widens the layout around it
  Object.assign(renderer.domElement.style, { display: "block", position: "absolute", inset: "0", width: "100%", height: "100%" });
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 50);
  camera.position.set(0, 2.15, 4.05);
  camera.lookAt(0, -0.02, 0);

  // world: turned by the visitor; dial: the zodiac, turned so the Lagna is on the left
  const world = new THREE.Group();
  const dial = new THREE.Group();
  world.add(dial);
  const orbits = new THREE.Group(); // a faint circle at each body's distance, redrawn with the bodies
  dial.add(orbits);
  scene.add(world);
  const glow = glowTexture();
  const disposables: { dispose(): void }[] = [renderer, glow];
  const track = <T extends { dispose(): void }>(d: T): T => {
    disposables.push(d);
    return d;
  };

  // stars, on a far sphere (fixed: only the instrument turns)
  {
    const n = 650;
    const positions = new Float32Array(n * 3);
    let seed = 7;
    const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < n; i++) {
      const u = random() * 2 - 1, t = random() * Math.PI * 2, r = 9 + random() * 6;
      const s = Math.sqrt(1 - u * u);
      positions.set([r * s * Math.cos(t), r * u, r * s * Math.sin(t)], i * 3);
    }
    const geometry = track(new THREE.BufferGeometry());
    geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    scene.add(new THREE.Points(geometry, track(new THREE.PointsMaterial({ color: IVORY, size: 1.6, sizeAttenuation: false, transparent: true, opacity: 0.55 }))));
  }

  // the celestial sphere: faint great circles through the poles of the ecliptic
  {
    const sphere = new THREE.Group();
    for (let i = 0; i < 6; i++) {
      const c = circle(1.42, IVORY, 0.05, 120);
      c.rotation.set(Math.PI / 2, 0, (i * Math.PI) / 6);
      sphere.add(c);
    }
    for (const y of [-0.9, -0.5, 0.5, 0.9]) {
      const r = Math.sqrt(1.42 ** 2 - y ** 2);
      const c = circle(r, IVORY, 0.045, 100);
      c.position.y = y;
      sphere.add(c);
    }
    world.add(sphere);
  }

  // the horizon: the far half of the band is above it, the near half below
  // (in world terms, not on the dial: longitudes 180°-360° on the dial convention are the far half)
  const above = flatRing(0, R_RASHI_IN, 180, 180, track(new THREE.MeshBasicMaterial({ color: SAFFRON, transparent: true, opacity: 0.07, side: THREE.DoubleSide, depthWrite: false })));
  const below = flatRing(0, R_RASHI_IN, 0, 180, track(new THREE.MeshBasicMaterial({ color: new THREE.Color("#060607"), transparent: true, opacity: 0.55, side: THREE.DoubleSide, depthWrite: false })));
  world.add(above, below);
  {
    const line = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-R_NAK_IN, 0.002, 0), new THREE.Vector3(R_NAK_IN, 0.002, 0)]),
      track(new THREE.LineDashedMaterial({ color: SAFFRON, dashSize: 0.04, gapSize: 0.05, transparent: true, opacity: 0.8 })),
    );
    line.computeLineDistances();
    world.add(line);
    // Facing south, as an Indian chart is drawn: the east (where signs rise) on the left
    const east = textSprite([{ text: "East", font: fonts.sans, colour: "#ffc999", size: 24 }], 0.075);
    east.position.set(-R_RASHI_OUT - 0.1, 0.14, 0);
    const west = textSprite([{ text: "West", font: fonts.sans, colour: "rgba(255,201,153,0.75)", size: 24 }], 0.075);
    west.position.set(R_RASHI_OUT + 0.1, 0.14, 0);
    const up = textSprite([{ text: "Above the horizon", font: fonts.sans, colour: "rgba(255,201,153,0.45)", size: 20 }], 0.06);
    up.position.set(0, 0.03, -0.55);
    world.add(east, west, up);
    // the Lagna pointer, outside the band in the east
    const pointer = new THREE.Mesh(track(new THREE.ConeGeometry(0.035, 0.11, 3)), track(new THREE.MeshBasicMaterial({ color: KUMKUM })));
    pointer.rotation.z = -Math.PI / 2;
    pointer.position.set(-R_RASHI_OUT - 0.09, 0, 0);
    world.add(pointer);
    const lagnaGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: KUMKUM, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.8 }));
    lagnaGlow.scale.setScalar(0.3);
    lagnaGlow.position.copy(pointer.position);
    world.add(lagnaGlow);
  }

  // the rashi band, nakshatra band and degree scale (on the dial, which turns with the Lagna)
  const signMaterials: THREE.MeshBasicMaterial[] = [];
  for (let i = 0; i < 12; i++) {
    const m = track(new THREE.MeshBasicMaterial({ color: i % 2 ? new THREE.Color("#29282e") : new THREE.Color("#313037"), transparent: true, opacity: 0.85, side: THREE.DoubleSide, depthWrite: false }));
    signMaterials.push(m);
    dial.add(flatRing(R_RASHI_IN, R_RASHI_OUT, i * 30 + 0.35, 29.3, m));
    const label = textSprite(
      [
        { text: RASHI_DEVA[i], font: fonts.deva, colour: "#ffd2a6", size: 34 },
        { text: RASHI_EN[i], font: fonts.sans, colour: "rgba(255,210,166,0.55)", size: 15 },
      ],
      0.15,
    );
    label.position.copy(onDial(i * 30 + 15, (R_RASHI_IN + R_RASHI_OUT) / 2, 0.06));
    dial.add(label);
  }
  const moonNak = flatRing(R_NAK_IN, R_NAK_OUT, 0, 360 / 27, track(new THREE.MeshBasicMaterial({ color: SAFFRON, transparent: true, opacity: 0.35, side: THREE.DoubleSide, depthWrite: false })));
  moonNak.visible = false;
  dial.add(moonNak);
  {
    const ticks: THREE.Vector3[] = [];
    for (let k = 0; k < 27; k++) ticks.push(onDial((k * 360) / 27, R_NAK_IN, 0.001), onDial((k * 360) / 27, R_NAK_OUT, 0.001));
    for (let d = 0; d < 360; d += 5) ticks.push(onDial(d, R_NAK_OUT, 0.001), onDial(d, d % 30 === 0 ? R_RASHI_IN + 0.02 : R_NAK_OUT + 0.012, 0.001));
    dial.add(new THREE.LineSegments(track(new THREE.BufferGeometry().setFromPoints(ticks)), track(new THREE.LineBasicMaterial({ color: SAFFRON, transparent: true, opacity: 0.45 }))));
    for (const r of [R_NAK_IN, R_RASHI_IN, R_RASHI_OUT]) dial.add(circle(r, SAFFRON, r === R_RASHI_OUT ? 0.9 : 0.4));
    const rim = new THREE.Mesh(track(new THREE.TorusGeometry(R_RASHI_OUT + 0.012, 0.006, 6, 200)), track(new THREE.MeshBasicMaterial({ color: SAFFRON })));
    rim.rotation.x = Math.PI / 2;
    dial.add(rim);
  }

  // the grahas
  const grahas = new Map<string, Graha>();
  const hitTargets: THREE.Mesh[] = [];
  // invisible but still hit-tested: a generous target for a finger
  const hitMaterial = track(new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, colorWrite: false }));
  const sphere = track(new THREE.SphereGeometry(1, 32, 20));
  const hitSphere = track(new THREE.SphereGeometry(0.13, 8, 6));
  // light for the bodies: from the upper left and a little in front, so each shows a lit side
  scene.add(new THREE.AmbientLight(0xffffff, 0.55));
  const sunlight = new THREE.DirectionalLight(0xfff1e0, 2.2);
  sunlight.position.set(-2, 3, 3);
  scene.add(sunlight);
  const loader = new THREE.TextureLoader();
  function surface(url: string): THREE.Texture {
    const t = track(loader.load(url, () => wake()));
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  }
  // the Earth at the centre: the zodiac and the grahas are the sky as seen from here
  {
    const earth = new THREE.Mesh(sphere, track(new THREE.MeshLambertMaterial({ map: surface("/textures/earth.jpg") })));
    earth.scale.setScalar(0.07);
    earth.position.y = 0.07;
    earth.rotation.set(0.41, 1.4, 0); // the axis tilted, India towards the viewer
    const air = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: new THREE.Color("#7fb2ff"), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.5 }));
    air.scale.setScalar(0.24);
    air.position.y = 0.07;
    world.add(air, earth);
    const you = textSprite([{ text: "Earth", font: fonts.sans, colour: "rgba(190,215,255,0.8)", size: 20 }], 0.055);
    you.position.set(0, 0.19, 0);
    world.add(you);
  }
  function body(name: string): { core: THREE.Object3D; glowSize: number } {
    const kind = SURFACE[name];
    if (!kind) {
      // Rahu, Ketu: a dark point with a glowing rim, like the Moon in front of the Sun
      const dot = new THREE.Mesh(sphere, track(new THREE.MeshBasicMaterial({ color: new THREE.Color("#1c1c24") })));
      dot.scale.setScalar(0.045);
      const core = new THREE.Group(); // scaled when selected; the dot keeps its own size inside
      core.add(dot);
      return { core, glowSize: 0.26 };
    }
    const material =
      name === "Sun"
        ? new THREE.MeshBasicMaterial({ map: surface(kind.map) })
        : new THREE.MeshLambertMaterial({ map: surface(kind.map) });
    const ball = new THREE.Mesh(sphere, track(material));
    ball.rotation.set(0.35, Math.random() * Math.PI * 2, 0.12);
    const core = new THREE.Group();
    core.add(ball);
    ball.scale.setScalar(kind.size);
    if (name === "Saturn") {
      const ring = new THREE.RingGeometry(kind.size * 1.25, kind.size * 2.25, 64, 1);
      // map u across the ring (inner to outer), as the ring texture runs
      const pos = ring.attributes.position as THREE.BufferAttribute;
      const uv = ring.attributes.uv as THREE.BufferAttribute;
      const v = new THREE.Vector3();
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i);
        uv.setXY(i, (v.length() - kind.size * 1.25) / (kind.size * 1.0), 0.5);
      }
      const rings = new THREE.Mesh(
        track(ring),
        track(new THREE.MeshLambertMaterial({ map: surface("/textures/saturn-ring.png"), transparent: true, side: THREE.DoubleSide, depthWrite: false })),
      );
      rings.rotation.x = -Math.PI / 2 + 0.45;
      core.add(rings);
    }
    return { core, glowSize: name === "Sun" ? 0.34 : kind.size * 2.6 };
  }
  function graha(name: string): Graha {
    const existing = grahas.get(name);
    if (existing) return existing;
    const colour = new THREE.Color(GRAHA_COLOUR[name] ?? "#ffffff");
    const group = new THREE.Group();
    const { core, glowSize } = body(name);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: colour, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: SURFACE[name] && name !== "Sun" ? 0.45 : 0.9 }));
    halo.scale.setScalar(glowSize);
    const hit = new THREE.Mesh(hitSphere, hitMaterial);
    hit.userData.name = name;
    hitTargets.push(hit);
    const label = textSprite([{ text: GRAHA_SHORT[name] ?? name.slice(0, 2), font: fonts.deva, colour: "#fff3e4", size: 40 }], 0.085);
    label.position.y = 0.13;
    // the glow behind the body
    halo.renderOrder = -1;
    group.add(halo, core, hit, label);
    const stalk = new THREE.Line(
      track(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()])),
      track(new THREE.LineBasicMaterial({ color: colour, transparent: true, opacity: 0.35 })),
    );
    dial.add(group, stalk);
    const g = { group, core, glow: halo, glowSize, hit, stalk, label };
    grahas.set(name, g);
    return g;
  }

  let lagna = 0;
  let selected: string | null = null;
  const lagnaTarget = { value: 0 };

  function place(bodies: readonly SkyBody[]) {
    lagna = bodies.find((b) => b.name === "Lagna")?.longitude ?? 0;
    lagnaTarget.value = lagna;
    dial.rotation.y = rad(-lagna);
    const where = placements(bodies);
    for (const o of orbits.children as THREE.LineLoop[]) {
      o.geometry.dispose();
      (o.material as THREE.Material).dispose();
    }
    orbits.clear();
    for (const b of bodies) {
      if (b.name === "Lagna") continue;
      const g = graha(b.name);
      const { r, y } = where.get(b.name) ?? { r: R_PLANET, y: 0.12 };
      g.group.position.copy(onDial(b.longitude, r, y));
      // a faint circle at its distance, so how far each one is can be read at a glance
      if (b.distance_km) {
        const orbit = circle(r, new THREE.Color(GRAHA_COLOUR[b.name] ?? "#ffffff"), 0.12);
        orbit.position.y = PLANE_Y;
        orbits.add(orbit);
      }
      const foot = onDial(b.longitude, R_NAK_IN, 0);
      const positions = g.stalk.geometry.getAttribute("position") as THREE.BufferAttribute;
      positions.setXYZ(0, g.group.position.x, g.group.position.y, g.group.position.z);
      positions.setXYZ(1, foot.x, 0, foot.z);
      positions.needsUpdate = true;
      (g.label.material as THREE.SpriteMaterial).color.set(b.retrograde ? "#ff8fb0" : "#ffffff");
    }
    const moon = bodies.find((b) => b.name === "Moon");
    moonNak.visible = !!moon;
    // the ring is drawn from 0°; turning it about Y by a moves it to longitude a
    if (moon) moonNak.rotation.y = rad(Math.floor(moon.longitude / (360 / 27)) * (360 / 27));
    paint();
  }

  function paint() {
    for (const [name, g] of grahas) {
      const on = name === selected;
      g.core.scale.setScalar(on ? 1.5 : 1);
      g.glow.scale.setScalar(g.glowSize * (on ? 1.7 : 1));
      (g.stalk.material as THREE.LineBasicMaterial).opacity = on ? 0.95 : 0.35;
    }
    wake();
  }

  // ---- turning by hand, settling back ----
  const BASE_PITCH = 0;
  let yaw = 0, pitch = BASE_PITCH, vYaw = 0, vPitch = 0;
  let dragging = false, lastX = 0, lastY = 0, downX = 0, downY = 0, lastMove = 0, idleSince = performance.now();
  const canvas = renderer.domElement;
  const raycaster = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  function pick(clientX: number, clientY: number): string | null {
    const r = canvas.getBoundingClientRect();
    ndc.set(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    raycaster.setFromCamera(ndc, camera);
    const hit = raycaster.intersectObjects(hitTargets, false)[0];
    return (hit?.object.userData.name as string | undefined) ?? null;
  }
  const onDown = (e: PointerEvent) => {
    dragging = true;
    lastX = downX = e.clientX;
    lastY = downY = e.clientY;
    lastMove = performance.now();
    vYaw = vPitch = 0;
    canvas.setPointerCapture(e.pointerId);
  };
  let hovered: string | null = null;
  const onMove = (e: PointerEvent) => {
    if (!dragging) {
      if (e.pointerType === "mouse") {
        const name = pick(e.clientX, e.clientY);
        canvas.style.cursor = name ? "pointer" : "grab";
        if (name && name !== hovered) onPick(name, "hover");
        hovered = name;
      }
      return;
    }
    const now = performance.now();
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    const w = canvas.clientWidth || 1;
    yaw += (dx / w) * Math.PI;
    if (e.pointerType === "mouse") pitch = Math.max(-0.35, Math.min(0.75, pitch + (dy / w) * 2));
    const dt = Math.max(1, now - lastMove);
    vYaw = ((dx / w) * Math.PI) / dt * 16;
    vPitch = e.pointerType === "mouse" ? ((dy / w) * 2) / dt * 16 : 0;
    lastX = e.clientX;
    lastY = e.clientY;
    lastMove = now;
    idleSince = now;
    wake();
  };
  const onUp = (e: PointerEvent) => {
    if (!dragging) return;
    dragging = false;
    idleSince = performance.now();
    if (Math.hypot(e.clientX - downX, e.clientY - downY) < 6) {
      onPick(pick(e.clientX, e.clientY), "tap");
      vYaw = vPitch = 0;
    }
    if (reduce) vYaw = vPitch = 0;
    wake();
  };
  canvas.addEventListener("pointerdown", onDown);
  canvas.addEventListener("pointermove", onMove);
  canvas.addEventListener("pointerup", onUp);
  canvas.addEventListener("pointercancel", onUp);
  canvas.style.cursor = "grab";

  // ---- drawing: only while something moves, and only on screen ----
  let frame = 0;
  let visible = true;
  let entering = reduce ? 1 : 0;
  function wake() {
    if (!frame && visible) frame = requestAnimationFrame(tick);
  }
  function tick(now: number) {
    frame = 0;
    let moving = dragging;
    if (!dragging) {
      if (Math.abs(vYaw) > 1e-4 || Math.abs(vPitch) > 1e-4) {
        yaw += vYaw;
        pitch = Math.max(-0.35, Math.min(0.75, pitch + vPitch));
        vYaw *= 0.94;
        vPitch *= 0.9;
        moving = true;
      } else if (now - idleSince > 2500 && (Math.abs(yaw) > 1e-3 || Math.abs(pitch - BASE_PITCH) > 1e-3)) {
        // settle back so the east is on the left again, the shorter way round
        yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw));
        yaw *= reduce ? 0 : 0.93;
        pitch = BASE_PITCH + (pitch - BASE_PITCH) * (reduce ? 0 : 0.93);
        moving = true;
      } else if (Math.abs(yaw) > 1e-3 || Math.abs(pitch - BASE_PITCH) > 1e-3) {
        moving = true; // waiting to settle
      }
    }
    if (entering < 1) {
      entering = Math.min(1, entering + 0.012);
      moving = true;
    }
    const k = 1 - (1 - entering) ** 3;
    world.rotation.set(pitch + (1 - k) * 0.5, yaw - (1 - k) * 1.2, 0);
    world.scale.setScalar(0.9 + 0.1 * k);
    renderer.render(scene, camera);
    if (moving) wake();
  }

  const resize = () => {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // keep the whole band, with its labels, in view: it needs a box about 1.2 times as wide as tall
    camera.zoom = Math.min(zoom, (w / h / 1.2) * zoom);
    camera.updateProjectionMatrix();
    wake();
  };
  const ro = new ResizeObserver(resize);
  ro.observe(host);
  const io = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) wake();
  });
  io.observe(host);
  resize();

  return {
    setBodies(bodies) {
      place(bodies);
    },
    setHighlight(english) {
      signMaterials.forEach((m, i) => {
        const lit = RASHI_EN[i] === english;
        m.color.set(lit ? "#7a3a2a" : i % 2 ? "#29282e" : "#313037");
      });
      wake();
    },
    setSelected(name) {
      selected = name;
      paint();
    },
    dispose() {
      cancelAnimationFrame(frame);
      ro.disconnect();
      io.disconnect();
      canvas.removeEventListener("pointerdown", onDown);
      canvas.removeEventListener("pointermove", onMove);
      canvas.removeEventListener("pointerup", onUp);
      canvas.removeEventListener("pointercancel", onUp);
      scene.traverse((o) => {
        if (o instanceof THREE.Sprite) {
          o.material.map?.dispose();
          o.material.dispose();
        } else if (o instanceof THREE.Mesh || o instanceof THREE.Line) {
          o.geometry.dispose();
        }
      });
      disposables.forEach((d) => d.dispose());
      canvas.remove();
    },
  };
}
