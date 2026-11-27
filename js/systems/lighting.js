/*
 * 2D lighting. A light map is rendered at 2× world resolution:
 *   1. filled with the ambient colour (warm when the room lights are on,
 *      moonlit blue when off),
 *   2. every active light adds a smooth radial gradient ('lighter'),
 * then the renderer multiplies it over the scene and adds a faint glow
 * ('screen') around light sources. Pixel art stays crisp because only the
 * light map is smoothed.
 */
(function (HS) {
  'use strict';
  const C = HS.Config;
  const Cat = HS.Catalog;
  const LS = 2; // light-map resolution multiplier

  // Approximation of black-body colour (Tanner Helland's fit).
  function kelvin(k) {
    const t = k / 100;
    let r, g, b;
    if (t <= 66) {
      r = 255;
      g = 99.47 * Math.log(t) - 161.12;
      b = t <= 19 ? 0 : 138.52 * Math.log(t - 10) - 305.04;
    } else {
      r = 329.7 * Math.pow(t - 60, -0.1332);
      g = 288.12 * Math.pow(t - 60, -0.0755);
      b = 255;
    }
    const c = (v) => Math.max(0, Math.min(255, v));
    return [c(r), c(g), c(b)];
  }
  const hex = (h) => HS.Pix.hex2rgb(h);

  class Lighting {
    constructor() {
      this.map = HS.Pix.canvas(C.WORLD_W * LS, C.WORLD_H * LS);
      this.map.g.imageSmoothingEnabled = true;
      this.lights = [];
      this.ambient = [255, 255, 255];
    }

    ambientFor(settings) {
      const b = settings.brightness;
      if (settings.master) {
        const k = kelvin(settings.temperature);
        const f = 0.5 + 0.5 * b;
        return [0, 1, 2].map((i) => (255 * 0.42 + k[i] * 0.58) * f);
      }
      const f = 0.8 + 0.3 * b;
      return [38 * f, 44 * f, 78 * f];
    }

    lampColor(L, settings) {
      if (L.color === 'warm') return kelvin(Math.max(1600, settings.temperature - 600));
      const c = hex(L.color);
      // tint coloured flames slightly toward the chosen temperature
      const k = kelvin(settings.temperature);
      return [0, 1, 2].map((i) => c[i] * 0.85 + k[i] * 0.15);
    }

    gather(room, time) {
      const out = [];
      const settings = room.lighting;
      for (const it of room.items) {
        const def = Cat.get(it.id);
        const L = def.light;
        if (!L) continue;
        if (def.toggle && it.lit === false) continue;
        const p = HS.Sprites.lightPos(room, it);
        let I = L.intensity;
        if (L.flicker) {
          const ph = (it.x * 7.13 + it.y * 3.71) % 6.28;
          const n = Math.sin(time * 9.1 + ph) * 0.5 + Math.sin(time * 15.7 + ph * 2) * 0.3 + Math.sin(time * 4.3 + ph * 3) * 0.2;
          I *= 1 + n * L.flicker;
        }
        // The window shows moonlight: stronger when the room is dark.
        if (L.floor) I *= settings.master ? 0.35 : 1.0;
        out.push({ x: p.x, y: p.y, r: L.radius * (L.flicker ? 1 + Math.sin(time * 6 + it.x) * 0.015 : 1), c: this.lampColor(L, settings), I, floor: !!L.floor, uid: it.uid });
      }
      this.lights = out;
      return out;
    }

    render(room, time) {
      const settings = room.lighting;
      const g = this.map.g;
      const W = this.map.c.width,
        H = this.map.c.height;
      const amb = this.ambientFor(settings);
      this.ambient = amb;
      g.globalCompositeOperation = 'source-over';
      g.fillStyle = `rgb(${amb[0] | 0},${amb[1] | 0},${amb[2] | 0})`;
      g.fillRect(0, 0, W, H);
      // gentle vignette toward the front corners when dark
      if (!settings.master) {
        const vg = g.createRadialGradient(W / 2, H * 0.45, W * 0.2, W / 2, H * 0.5, W * 0.75);
        vg.addColorStop(0, 'rgba(0,0,0,0)');
        vg.addColorStop(1, 'rgba(0,0,10,0.25)');
        g.fillStyle = vg;
        g.fillRect(0, 0, W, H);
      }
      g.globalCompositeOperation = 'lighter';
      const lampScale = settings.master ? 0.55 : 1.0;
      for (const L of this.gather(room, time)) {
        const x = L.x * LS,
          y = L.y * LS,
          r = L.r * LS;
        const I = Math.min(1.4, L.I * (L.floor ? 1 : lampScale));
        const [cr, cg, cb] = L.c.map((v) => v | 0);
        const grad = L.floor ? g.createRadialGradient(x, y + r * 0.2, 0, x, y + r * 0.2, r) : g.createRadialGradient(x, y, 0, x, y, r);
        const st = [
          [0, 1],
          [0.18, 0.82],
          [0.42, 0.45],
          [0.7, 0.16],
          [1, 0],
        ];
        for (const [o, a] of st) grad.addColorStop(o, `rgba(${cr},${cg},${cb},${Math.max(0, Math.min(1, a * I))})`);
        g.fillStyle = grad;
        if (L.floor) {
          g.save();
          g.translate(x, y);
          g.scale(1, 0.75);
          g.translate(-x, -y);
          g.fillRect(x - r, y - r, r * 2, r * 2.6);
          g.restore();
        } else g.fillRect(x - r, y - r, r * 2, r * 2);
      }
      g.globalCompositeOperation = 'source-over';
    }

    // Multiply the light map over the scene, then add a subtle glow.
    composite(ctx, room) {
      ctx.save();
      ctx.imageSmoothingEnabled = true;
      ctx.globalCompositeOperation = 'multiply';
      ctx.drawImage(this.map.c, 0, 0, C.WORLD_W, C.WORLD_H);
      ctx.globalCompositeOperation = 'screen';
      const dark = room.lighting.master ? 0.55 : 1;
      for (const L of this.lights) {
        if (L.floor) continue;
        const r = L.r * 0.42;
        const [cr, cg, cb] = L.c.map((v) => v | 0);
        const a = Math.min(0.26, 0.16 * L.I * dark);
        const grad = ctx.createRadialGradient(L.x, L.y, 0, L.x, L.y, r);
        grad.addColorStop(0, `rgba(${cr},${cg},${cb},${a})`);
        grad.addColorStop(0.5, `rgba(${cr},${cg},${cb},${a * 0.35})`);
        grad.addColorStop(1, `rgba(${cr},${cg},${cb},0)`);
        ctx.fillStyle = grad;
        ctx.fillRect(L.x - r, L.y - r, r * 2, r * 2);
      }
      ctx.restore();
    }
  }

  Lighting.kelvin = kelvin;
  HS.Lighting = Lighting;
})(window.HS);
