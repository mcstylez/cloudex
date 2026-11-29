shader_type spatial;
// Skin + layered face features projected from the front onto the head mesh.
// Every feature is a small, nearest-filtered pixel texture with its own
// position / size / rotation, so features move independently but always stay
// painted on the head surface.
render_mode diffuse_lambert_wrap, specular_disabled, cull_back;

uniform vec3 skin_color : source_color = vec3(0.98, 0.84, 0.72);
uniform vec3 shade_color : source_color = vec3(0.85, 0.62, 0.55);
uniform vec3 brow_color : source_color = vec3(0.2, 0.13, 0.08);
uniform vec3 nose_color : source_color = vec3(0.2, 0.12, 0.08);
uniform vec3 facial_hair_color : source_color = vec3(0.35, 0.22, 0.12); // moustache
uniform vec3 beard_color : source_color = vec3(0.35, 0.22, 0.12);
uniform float face_px = 72.0; // pixel grid for the procedural mole

uniform sampler2D eye_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 eye_xf = vec4(0.30, -0.02, 0.36, 0.36); // spacing, y, size x, size y
uniform float eye_rot = 0.0;
uniform vec2 eye_asym = vec2(0.0); // (dy, drot) for the mirrored eye
uniform sampler2D brow_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 brow_xf = vec4(0.31, 0.28, 0.34, 0.17);
uniform float brow_rot = 0.0;
uniform vec2 brow_asym = vec2(0.0);
uniform sampler2D nose_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 nose_xf = vec4(0.0, -0.24, 0.22, 0.22); // x, y, size
uniform float nose_rot = 0.0;
uniform sampler2D mouth_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 mouth_xf = vec4(0.0, -0.5, 0.42, 0.25);
uniform float mouth_rot = 0.0;
uniform sampler2D glasses_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 glasses_xf = vec4(0.0, -0.02, 1.28, 0.48);
uniform sampler2D mustache_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 mustache_xf = vec4(0.0, -0.38, 0.5, 0.2);
uniform sampler2D beard_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 beard_xf = vec4(0.0, -0.66, 1.75, 1.3);
uniform sampler2D cheek_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 cheek_xf = vec4(0.44, -0.28, 0.30, 0.30);
uniform sampler2D mask_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 mask_xf = vec4(0.0, -0.12, 2.3, 2.3);
uniform sampler2D wrinkle_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 wrinkle_xf = vec4(0.0, -0.15, 1.6, 1.6);
uniform sampler2D tattoo_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 tattoo_xf = vec4(0.0, -0.15, 1.6, 1.6);
uniform sampler2D marks_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 marks_xf = vec4(0.0, -0.15, 1.6, 1.6);
uniform vec4 mole_xf = vec4(0.3, -0.45, 0.025, 0.0); // x, y, radius, enabled

varying vec3 lp;
varying vec3 ln;

void vertex() {
	lp = VERTEX;
	ln = NORMAL;
}

vec4 feat(sampler2D t, vec2 p, vec2 c, vec2 s, float r, bool mirror) {
	vec2 d = p - c;
	if (mirror) { d.x = -d.x; }
	float cs = cos(r);
	float sn = sin(r);
	d = vec2(cs * d.x - sn * d.y, sn * d.x + cs * d.y);
	vec2 uv = d / s + 0.5;
	uv.y = 1.0 - uv.y;
	// Mip level comes from the continuous uv (textureGrad); sampling a texture
	// only inside a branch made the GPU pick a blurry mip at the feature's
	// border, which showed up as faint boxes around eyes, nose and brows.
	vec2 gx = dFdx(uv);
	vec2 gy = dFdy(uv);
	float inside = step(0.0, uv.x) * step(0.0, uv.y) * step(uv.x, 1.0) * step(uv.y, 1.0);
	return textureGrad(t, clamp(uv, vec2(0.0), vec2(1.0)), gx, gy) * inside;
}

vec3 over(vec3 base, vec4 f) { return mix(base, f.rgb, f.a); }
vec3 over_tint(vec3 base, vec4 f, vec3 tint) { return mix(base, tint, f.a); }

void fragment() {
	vec3 col = skin_color;
	// very soft darkening towards the sides/underside to keep volume subtle
	float facing = clamp(ln.z, -1.0, 1.0);
	col = mix(col, col * vec3(0.96, 0.93, 0.92), clamp(-lp.y * 0.12, 0.0, 0.12));
	float front = smoothstep(0.08, 0.35, ln.z);
	vec2 p = lp.xy;

	if (ln.z > -0.2) {
		vec4 c;
		c = feat(cheek_tex, p, vec2(-cheek_xf.x, cheek_xf.y), cheek_xf.zw, 0.0, false);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front));
		c = feat(cheek_tex, p, vec2(cheek_xf.x, cheek_xf.y), cheek_xf.zw, 0.0, true);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front));

		// mole (pixel-snapped dot)
		if (mole_xf.w > 0.5) {
			vec2 q = p;
			if (distance(q, mole_xf.xy) < mole_xf.z) { col = mix(col, vec3(0.16, 0.1, 0.08), front); }
		}

		// wrinkles, face tattoos and markings (full-face layers)
		c = feat(wrinkle_tex, p, wrinkle_xf.xy, wrinkle_xf.zw, 0.0, false);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front * 0.8));
		c = feat(tattoo_tex, p, tattoo_xf.xy, tattoo_xf.zw, 0.0, false);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front * 0.92));
		c = feat(marks_tex, p, marks_xf.xy, marks_xf.zw, 0.0, false);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front));

		c = feat(beard_tex, p, beard_xf.xy, beard_xf.zw, 0.0, false);
		col = over_tint(col, c * vec4(1.0, 1.0, 1.0, smoothstep(-0.2, 0.2, ln.z)), beard_color);

		c = feat(mouth_tex, p, mouth_xf.xy, mouth_xf.zw, mouth_rot, false);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front));

		c = feat(mustache_tex, p, mustache_xf.xy, mustache_xf.zw, 0.0, false);
		col = over_tint(col, c * vec4(1.0, 1.0, 1.0, front), facial_hair_color);

		// a mask hides skin, mouth and facial hair; the character's own eyes,
		// brows and nose are drawn on top of it
		c = feat(mask_tex, p, mask_xf.xy, mask_xf.zw, 0.0, false);
		col = over(col, c * vec4(1.0, 1.0, 1.0, smoothstep(-0.12, 0.1, ln.z)));

		c = feat(nose_tex, p, nose_xf.xy, nose_xf.zw, nose_rot, false);
		col = over_tint(col, c * vec4(1.0, 1.0, 1.0, front), nose_color);

		// eyes: viewer-left eye at -x (canvas as drawn), the other one mirrored
		c = feat(eye_tex, p, vec2(-eye_xf.x, eye_xf.y), eye_xf.zw, eye_rot, false);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front));
		c = feat(eye_tex, p, vec2(eye_xf.x, eye_xf.y + eye_asym.x), eye_xf.zw, eye_rot + eye_asym.y, true);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front));

		c = feat(brow_tex, p, vec2(-brow_xf.x, brow_xf.y), brow_xf.zw, brow_rot, false);
		col = over_tint(col, c * vec4(1.0, 1.0, 1.0, front), brow_color);
		c = feat(brow_tex, p, vec2(brow_xf.x, brow_xf.y + brow_asym.x), brow_xf.zw, brow_rot + brow_asym.y, true);
		col = over_tint(col, c * vec4(1.0, 1.0, 1.0, front), brow_color);

		c = feat(glasses_tex, p, glasses_xf.xy, glasses_xf.zw, 0.0, false);
		col = over(col, c * vec4(1.0, 1.0, 1.0, front));

	}
	ALBEDO = col;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
