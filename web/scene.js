/* The 3D picture at the top of the page: a lens scans submissions and links the lines they share.
   Built with three.js. If the browser has no 3D support, the page simply works without it. */
import * as THREE from "/vendor/three.module.js";

const canvas = document.getElementById("scene");
const hero = document.getElementById("top");
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
// Colours come from the style sheet, so the picture follows the chosen theme.
const theme = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const tinted = [];   // materials that must change colour with the theme
const tint = (material, role) => (tinted.push([material, role]), material);

/* ---------- Drawing the paper sheets ---------- */

function paint(width, height, draw) {
  const board = document.createElement("canvas");
  board.width = width;
  board.height = height;
  draw(board.getContext("2d"));
  const texture = new THREE.CanvasTexture(board);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

const LINE_Y = i => 74 + i * 34;
const LINE_WIDTHS = [230, 262, 205, 250, 270, 190, 255, 236, 150];

function pageTexture() {
  return paint(340, 440, ctx => {
    const shade = ctx.createLinearGradient(0, 0, 340, 440);
    shade.addColorStop(0, theme("--s-sheet-a"));
    shade.addColorStop(1, theme("--s-sheet-b"));
    ctx.fillStyle = shade;
    ctx.beginPath(); ctx.roundRect(4, 4, 332, 432, 22); ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = "rgba(255,255,255,.55)";
    ctx.stroke();
    ctx.fillStyle = theme("--s-metal");
    ctx.beginPath(); ctx.roundRect(34, 32, 120, 14, 7); ctx.fill();
    ctx.fillStyle = "rgba(255,255,255,.22)";
    LINE_WIDTHS.forEach((w, i) => { ctx.beginPath(); ctx.roundRect(34, LINE_Y(i), w, 11, 5); ctx.fill(); });
  });
}

function highlightTexture(shared) {
  return paint(340, 440, ctx => {
    ctx.shadowColor = theme("--s-accent");
    ctx.shadowBlur = 22;
    ctx.fillStyle = theme("--s-third");
    for (const i of shared) { ctx.beginPath(); ctx.roundRect(34, LINE_Y(i), LINE_WIDTHS[i], 11, 5); ctx.fill(); }
  });
}

function sheet(texture, opacity = 1) {
  const material = new THREE.MeshBasicMaterial({ map: texture, transparent: true, opacity, depthWrite: opacity > 0.9 });
  return new THREE.Mesh(new THREE.PlaneGeometry(2.3, 2.98), material);
}

const glow = (role, opacity) => tint(new THREE.MeshBasicMaterial({
  transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false,
}), role);

/* ---------- The scene ---------- */

function start() {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x000000, 12, 26);
  const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 60);
  camera.position.z = 13;
  const stage = new THREE.Group();
  scene.add(stage);

  scene.add(new THREE.AmbientLight(0xffffff, 0.6));
  const key = new THREE.DirectionalLight(0xffffff, 3);
  key.position.set(4, 5, 6);
  const rim = tint(new THREE.PointLight(0xffffff, 30, 20), "--s-accent");
  rim.position.set(-4, -2, 3);
  scene.add(key, rim);

  // The two submissions being compared.
  let page = pageTexture();
  const pages = [
    { x: -1.75, y: 0.15, z: 0, turn: 0.3, shared: [1, 2, 5] },
    { x: 1.75, y: -0.15, z: -0.35, turn: -0.32, shared: [3, 4, 7] },
  ].map(spec => {
    const group = new THREE.Group();
    group.position.set(spec.x, spec.y, spec.z);
    group.rotation.y = spec.turn;
    const marks = sheet(highlightTexture(spec.shared), 0.2);
    marks.position.z = 0.02;
    const beam = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 0.07), glow("--s-accent", 0.75));
    beam.position.z = 0.04;
    group.add(sheet(page), marks, beam);
    stage.add(group);
    return { ...spec, group, marks, beam };
  });

  // Other submissions drifting further away.
  const others = Array.from({ length: 9 }, (_, i) => {
    const mesh = sheet(page, 0.22 + (i % 3) * 0.07);
    const angle = i / 9 * Math.PI * 2;
    mesh.position.set(Math.cos(angle) * (4.4 + i % 2), Math.sin(angle) * 2.9, -4 - (i % 4));
    mesh.rotation.set(0.1, Math.sin(angle) * 0.5, Math.cos(angle) * 0.18);
    mesh.scale.setScalar(0.55);
    stage.add(mesh);
    return mesh;
  });

  // Arcs joining the shared lines, with a spark travelling along each one.
  stage.updateMatrixWorld(true);
  const spot = (doc, line) => doc.group.localToWorld(new THREE.Vector3(0, (220 - LINE_Y(line) - 5) / 440 * 2.98, 0.08));
  const links = pages[0].shared.map((line, n) => {
    const from = spot(pages[0], line), to = spot(pages[1], pages[1].shared[n]);
    const middle = from.clone().add(to).multiplyScalar(0.5).add(new THREE.Vector3(0, 0.45 - n * 0.3, 1.1 + n * 0.2));
    const curve = new THREE.QuadraticBezierCurve3(from, middle, to);
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 48, 0.014, 8), glow(n === 1 ? "--s-metal" : "--s-accent", 0.4));
    const spark = new THREE.Mesh(new THREE.SphereGeometry(0.065, 12, 12), glow("--s-metal", 1));
    stage.add(tube, spark);
    return { curve, tube, spark, offset: n / 3 };
  });

  // The magnifying lens.
  const metal = tint(new THREE.MeshStandardMaterial({ metalness: 0.85, roughness: 0.28 }), "--s-metal");
  const lens = new THREE.Group();
  const glass = new THREE.Mesh(new THREE.CircleGeometry(0.72, 48), glow("--s-accent", 0.09));
  const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.13, 0.95, 24), metal);
  handle.position.set(0.88, -0.88, 0);
  handle.rotation.z = Math.PI / 4;
  lens.add(new THREE.Mesh(new THREE.TorusGeometry(0.76, 0.09, 24, 72), metal), glass, handle);
  stage.add(lens);

  // Radar rings behind everything.
  const rings = [3.4, 4.5, 5.8].map((radius, i) => {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(radius, 0.008, 6, 140, Math.PI * 1.55), glow(["--s-metal", "--s-accent", "--s-third"][i], 0.35));
    ring.position.z = -3 - i * 0.6;
    stage.add(ring);
    return ring;
  });

  // Fine dust.
  const dust = new Float32Array(700 * 3);
  for (let i = 0; i < dust.length; i += 3) {
    dust[i] = (Math.random() - 0.5) * 30;
    dust[i + 1] = (Math.random() - 0.5) * 16;
    dust[i + 2] = (Math.random() - 0.5) * 12 - 3;
  }
  const cloud = new THREE.BufferGeometry();
  cloud.setAttribute("position", new THREE.BufferAttribute(dust, 3));
  const stars = new THREE.Points(cloud, tint(new THREE.PointsMaterial({
    size: 0.045, transparent: true, opacity: 0.7, depthWrite: false,
  }), "--s-third"));
  scene.add(stars);

  const pointer = { x: 0, y: 0 };
  addEventListener("pointermove", e => {
    pointer.x = e.clientX / innerWidth - 0.5;
    pointer.y = e.clientY / innerHeight - 0.5;
  }, { passive: true });

  function draw(seconds) {
    const t = seconds;
    lens.position.set(Math.sin(t * 0.55) * 2.15, Math.sin(t * 1.1) * 0.7 - 0.1, 1.55);
    lens.rotation.set(Math.sin(t * 0.8) * 0.14, Math.sin(t * 0.55) * -0.28, Math.sin(t * 0.4) * 0.08);

    let found = 0;
    pages.forEach((doc, i) => {
      const near = Math.max(0, 1 - Math.abs(lens.position.x - doc.x) / 2.6);
      found = Math.max(found, near);
      doc.marks.material.opacity = 0.18 + near * 0.82;
      doc.beam.position.y = Math.sin(t * 1.3 + i * 2) * 1.38;
      doc.group.position.y = doc.y + Math.sin(t * 0.8 + i * 3) * 0.07;
    });
    for (const link of links) {
      link.tube.material.opacity = 0.18 + found * 0.45;
      link.spark.position.copy(link.curve.getPoint((t * 0.32 + link.offset) % 1));
    }
    others.forEach((mesh, i) => { mesh.position.y += Math.sin(t * 0.6 + i) * 0.0015; });
    rings.forEach((ring, i) => { ring.rotation.z = t * (0.08 + i * 0.03) * (i % 2 ? -1 : 1); });
    stars.rotation.y = t * 0.012;

    stage.rotation.y += (pointer.x * 0.34 - stage.rotation.y) * 0.05;
    stage.rotation.x += (pointer.y * 0.16 - stage.rotation.x) * 0.05;
    renderer.render(scene, camera);
  }

  // Repaint everything in the colours of the chosen theme.
  function recolour() {
    scene.fog.color.set(theme("--page"));
    for (const [material, role] of tinted) material.color.set(theme(role));
    const fresh = pageTexture();
    for (const doc of pages) {
      doc.group.children[0].material.map = fresh;
      doc.marks.material.map.dispose();
      doc.marks.material.map = highlightTexture(doc.shared);
    }
    for (const mesh of others) mesh.material.map = fresh;
    page.dispose();
    page = fresh;
  }
  recolour();
  addEventListener("themechange", () => { recolour(); draw(calm ? 2.4 : performance.now() / 1000); });

  function resize() {
    const width = hero.clientWidth, height = hero.clientHeight;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const wide = width > 860;
    const halfWidth = Math.tan(camera.fov * Math.PI / 360) * camera.position.z * camera.aspect;
    stage.position.set(wide ? halfWidth * 0.47 : 0, wide ? -0.15 : -0.6, 0);
    stage.scale.setScalar(wide ? Math.min(1, halfWidth / 8.8) : 0.7);
    draw(calm ? 2.4 : performance.now() / 1000);
  }
  new ResizeObserver(resize).observe(hero);

  if (calm) return;   // a single still picture for people who prefer less motion

  // Only animate while the picture can actually be seen.
  let visible = true, frame = 0;
  const loop = now => {
    draw(now / 1000);
    frame = requestAnimationFrame(loop);
  };
  const update = () => {
    cancelAnimationFrame(frame);
    if (visible && !document.hidden) frame = requestAnimationFrame(loop);
  };
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; update(); }).observe(hero);
  document.addEventListener("visibilitychange", update);
  canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); cancelAnimationFrame(frame); });
  canvas.addEventListener("webglcontextrestored", update);
}

/* Started last, once everything above is defined. */
try {
  start();
} catch (error) {
  canvas.remove();
  console.warn("3D scene unavailable:", error.message);
}
