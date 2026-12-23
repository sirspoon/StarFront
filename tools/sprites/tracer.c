// A small ray tracer for baking StarFront's sprites (see tools/sprites/bake.py).
//
// Models are lists of simple solids: convex solids (a set of planes: boxes, wedges, prisms,
// anything convex), ellipsoids, capsules, capped cylinders and shells (rounded, tapered boxes:
// armour plates and limbs). The camera looks straight down
// (the game's view), so one picture serves every heading: the game turns the sprite, and its
// own lights shade it through the normal map this writes. The only light baked in comes from
// straight overhead (sky and soft sun), which looks the same at any heading.
//
// Textures are worked out here at the 3D point each ray hits: Python picks a pattern, up to
// five colours, a scale and how worn, dirty or burnt the surface is.
//
// Build: cc -O3 -shared -fPIC -o tracer.so tracer.c -lm   (bake.py does it)

#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define MAXPL 40
enum { CONVEX = 0, ELLIPSOID = 1, CAPSULE = 2, CYLINDER = 3, SHELL = 4 };
enum { PAT_PLAIN = 0, PAT_PLATES = 1, PAT_CAMO = 2, PAT_TRACK = 3, PAT_GRILLE = 4, PAT_METAL = 5,
       PAT_SUNBURST = 6, PAT_LENS = 7, PAT_GLOW = 8, PAT_CLOTH = 9, PAT_TREAD = 10, PAT_CHAIN = 11, PAT_SCROLL = 12, PAT_PAINT = 13 };

typedef struct {
    int type, mat, np, pad;
    float pl[MAXPL][4];   // convex: inside where dot(n, x) <= d for every plane (n, d)
    float c[3];           // ellipsoid centre
    float m[9];           // ellipsoid: world -> unit sphere, row-major
    float a[3], b[3];     // capsule / cylinder axis ends
    float r;
    float lo[3], hi[3];   // bounding box
} Prim;

typedef struct {
    float col[5][3];
    int ncol, pattern;
    float scale, wear, dirt, burn, emit, shine;
    float p0[3], p1[3];   // pattern parameters (a centre, a phase, an axis ...)
} Mat;

typedef struct { float lo[3], hi[3]; int left, right, start, count; } Node;

static Prim *P; static int NP; static Mat *M;
static Node *nodes; static int nnodes; static int *order;

// ------------------------------------------------------------------ small vector helpers
static inline float dot3(const float *a, const float *b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }
static inline void norm3(float *v) { float l = sqrtf(dot3(v, v)); if (l > 1e-12f) { v[0] /= l; v[1] /= l; v[2] /= l; } }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
static inline float smooth(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
static inline float fractf(float x) { return x - floorf(x); }

static uint32_t rng_state;
static inline float rnd(void) { rng_state ^= rng_state << 13; rng_state ^= rng_state >> 17; rng_state ^= rng_state << 5; return (rng_state & 0xffffff) / 16777216.0f; }

static inline float hash3(int x, int y, int z) {
    uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u;
    h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16;
    return (h & 0xffffff) / 16777216.0f;
}
static float vnoise(float x, float y, float z) {
    int ix = (int)floorf(x), iy = (int)floorf(y), iz = (int)floorf(z);
    float fx = x - ix, fy = y - iy, fz = z - iz;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
    float v[8];
    for (int k = 0; k < 8; k++) v[k] = hash3(ix + (k & 1), iy + ((k >> 1) & 1), iz + ((k >> 2) & 1));
    float a = mixf(mixf(v[0], v[1], fx), mixf(v[2], v[3], fx), fy);
    float b = mixf(mixf(v[4], v[5], fx), mixf(v[6], v[7], fx), fy);
    return mixf(a, b, fz);
}
static float fbm(float x, float y, float z, int oct) {
    float s = 0, a = 0.5f, f = 1, tot = 0;
    for (int i = 0; i < oct; i++) { s += a * vnoise(x * f, y * f, z * f); tot += a; a *= 0.5f; f *= 2.03f; }
    return s / tot;
}

// ------------------------------------------------------------------ intersections
// Each returns the distance to where the ray enters the solid (> eps), or -1, and the normal there.
static float hit_convex(const Prim *p, const float *o, const float *d, float *n) {
    float t0 = -1e30f, t1 = 1e30f; int best = -1;
    for (int i = 0; i < p->np; i++) {
        const float *q = p->pl[i];
        float den = q[0]*d[0] + q[1]*d[1] + q[2]*d[2];
        float dist = q[3] - (q[0]*o[0] + q[1]*o[1] + q[2]*o[2]);
        if (fabsf(den) < 1e-9f) { if (dist < 0) return -1; continue; }
        float t = dist / den;
        if (den < 0) { if (t > t0) { t0 = t; best = i; } }
        else if (t < t1) t1 = t;
        if (t0 > t1) return -1;
    }
    if (best < 0 || t0 < 1e-4f) return -1;
    n[0] = p->pl[best][0]; n[1] = p->pl[best][1]; n[2] = p->pl[best][2];
    return t0;
}

static float hit_ellipsoid(const Prim *p, const float *o, const float *d, float *n) {
    const float *m = p->m;
    float oc[3] = { o[0] - p->c[0], o[1] - p->c[1], o[2] - p->c[2] };
    float uo[3], ud[3];
    for (int i = 0; i < 3; i++) { uo[i] = m[i*3]*oc[0] + m[i*3+1]*oc[1] + m[i*3+2]*oc[2]; ud[i] = m[i*3]*d[0] + m[i*3+1]*d[1] + m[i*3+2]*d[2]; }
    float a = dot3(ud, ud), b = dot3(uo, ud), c = dot3(uo, uo) - 1;
    float h = b * b - a * c;
    if (h < 0) return -1;
    float t = (-b - sqrtf(h)) / a;
    if (t < 1e-4f) return -1;
    float q[3] = { uo[0] + t*ud[0], uo[1] + t*ud[1], uo[2] + t*ud[2] };
    // the normal: the transpose of M times the unit-sphere normal (M holds 1/radius scaling)
    for (int i = 0; i < 3; i++) n[i] = m[i]*q[0] + m[3+i]*q[1] + m[6+i]*q[2];
    norm3(n);
    return t;
}

static float hit_sphere(const float *c, float r, const float *o, const float *d, float *n) {
    float oc[3] = { o[0]-c[0], o[1]-c[1], o[2]-c[2] };
    float b = dot3(oc, d), cc = dot3(oc, oc) - r*r, h = b*b - cc;
    if (h < 0) return -1;
    float t = -b - sqrtf(h);
    if (t < 1e-4f) return -1;
    for (int i = 0; i < 3; i++) n[i] = (o[i] + t*d[i] - c[i]) / r;
    return t;
}

static float hit_capsule(const Prim *p, const float *o, const float *d, float *n) {
    float ba[3] = { p->b[0]-p->a[0], p->b[1]-p->a[1], p->b[2]-p->a[2] };
    float oa[3] = { o[0]-p->a[0], o[1]-p->a[1], o[2]-p->a[2] };
    float baba = dot3(ba, ba), bard = dot3(ba, d), baoa = dot3(ba, oa), rdoa = dot3(d, oa), oaoa = dot3(oa, oa);
    float r = p->r;
    float a = baba - bard*bard;
    if (a > 1e-7f) {
        float b = baba*rdoa - baoa*bard, c = baba*oaoa - baoa*baoa - r*r*baba;
        float h = b*b - a*c;
        if (h < 0) return -1;
        float t = (-b - sqrtf(h)) / a;
        float y = baoa + t*bard;
        if (y > 0 && y < baba) {
            if (t < 1e-4f) return -1;
            for (int i = 0; i < 3; i++) n[i] = (oa[i] + t*d[i] - ba[i]*y/baba) / r;
            return t;
        }
        float t1 = hit_sphere(y <= 0 ? p->a : p->b, r, o, d, n);
        return t1;
    }
    return hit_sphere(bard > 0 ? p->a : p->b, r, o, d, n);
}

static float hit_cylinder(const Prim *p, const float *o, const float *d, float *n) {
    float ba[3] = { p->b[0]-p->a[0], p->b[1]-p->a[1], p->b[2]-p->a[2] };
    float oc[3] = { o[0]-p->a[0], o[1]-p->a[1], o[2]-p->a[2] };
    float baba = dot3(ba, ba), bard = dot3(ba, d), baoc = dot3(ba, oc);
    float ra = p->r, lba = sqrtf(baba);
    float k2 = baba - bard*bard;
    if (k2 < 1e-5f * baba) {
        // looking along the axis: only a cap can be hit
        float rad[3]; for (int i = 0; i < 3; i++) rad[i] = oc[i] - ba[i]*baoc/baba;
        if (dot3(rad, rad) > ra*ra) return -1;
        float t = bard > 0 ? (0 - baoc)/bard : (baba - baoc)/bard;
        if (t < 1e-4f) return -1;
        float s = bard > 0 ? -1.0f : 1.0f;
        for (int i = 0; i < 3; i++) n[i] = s * ba[i] / lba;
        return t;
    }
    float k1 = baba*dot3(oc, d) - baoc*bard;
    float k0 = baba*dot3(oc, oc) - baoc*baoc - ra*ra*baba;
    float h = k1*k1 - k2*k0;
    if (h < 0) return -1;
    h = sqrtf(h);
    float t = (-k1 - h) / k2;
    float y = baoc + t*bard;
    if (y > 0 && y < baba) {
        if (t < 1e-4f) return -1;
        for (int i = 0; i < 3; i++) n[i] = (oc[i] + t*d[i] - ba[i]*y/baba) / ra;
        return t;
    }
    t = ((y < 0 ? 0 : baba) - baoc) / bard;
    if (fabsf(k1 + k2*t) < h && t > 1e-4f) {
        float s = y < 0 ? -1.0f : 1.0f;
        for (int i = 0; i < 3; i++) n[i] = s * ba[i] / lba;
        return t;
    }
    return -1;
}

// A shell: in its own frame |y|^p + |z|^p + |x|^pe = 1, with y and z tapering along x (the
// length), cut off square at x = clip0 and clip1. pl[0] = taper y, taper z, p, pe; pl[1] = clips.
static inline float powi(float v, int p) { float r = v; while (--p > 0) r *= v; return r; }
static inline float shell_f(const Prim *p, const float *q) {
    float y = fabsf(q[1] / (1 + p->pl[0][0] * q[0])), z = fabsf(q[2] / (1 + p->pl[0][1] * q[0]));
    float f = powi(y, (int)p->pl[0][2]) + powi(z, (int)p->pl[0][2]) + powi(fabsf(q[0]), (int)p->pl[0][3]) - 1;
    return fmaxf(f, fmaxf(p->pl[1][0] - q[0], q[0] - p->pl[1][1]));
}
static float hit_shell(const Prim *p, const float *o, const float *d, float *n) {
    const float *m = p->m;
    float oc[3] = { o[0] - p->c[0], o[1] - p->c[1], o[2] - p->c[2] }, uo[3], ud[3];
    for (int i = 0; i < 3; i++) { uo[i] = m[i*3]*oc[0] + m[i*3+1]*oc[1] + m[i*3+2]*oc[2]; ud[i] = m[i*3]*d[0] + m[i*3+1]*d[1] + m[i*3+2]*d[2]; }
    float lim[3] = { 1.001f, 1.001f + fabsf(p->pl[0][0]), 1.001f + fabsf(p->pl[0][1]) }, t0 = 1e-4f, t1 = 1e30f;
    for (int k = 0; k < 3; k++) {
        if (fabsf(ud[k]) < 1e-9f) { if (fabsf(uo[k]) > lim[k]) return -1; continue; }
        float a = (-lim[k] - uo[k]) / ud[k], b = (lim[k] - uo[k]) / ud[k];
        if (a > b) { float s = a; a = b; b = s; }
        if (a > t0) t0 = a;
        if (b < t1) t1 = b;
        if (t0 >= t1) return -1;
    }
    float q[3], a = t0, b = -1;
    for (int i = 0; i < 3; i++) q[i] = uo[i] + a * ud[i];
    if (shell_f(p, q) < 0) return -1;  // starting inside it
    for (int k = 1; k <= 24; k++) {    // step along the ray to the first point inside, then close in
        float t = t0 + (t1 - t0) * k / 24;
        for (int i = 0; i < 3; i++) q[i] = uo[i] + t * ud[i];
        if (shell_f(p, q) < 0) { b = t; break; }
        a = t;
    }
    if (b < 0) return -1;
    for (int k = 0; k < 14; k++) {
        float t = 0.5f * (a + b);
        for (int i = 0; i < 3; i++) q[i] = uo[i] + t * ud[i];
        if (shell_f(p, q) < 0) b = t; else a = t;
    }
    float g[3];
    for (int i = 0; i < 3; i++) {
        float s = q[i]; q[i] = s + 2e-3f; float f1 = shell_f(p, q); q[i] = s - 2e-3f; g[i] = f1 - shell_f(p, q); q[i] = s;
    }
    for (int i = 0; i < 3; i++) n[i] = m[i]*g[0] + m[3+i]*g[1] + m[6+i]*g[2];
    norm3(n);
    return a;
}

static inline float hit_prim(const Prim *p, const float *o, const float *d, float *n) {
    switch (p->type) {
        case CONVEX: return hit_convex(p, o, d, n);
        case ELLIPSOID: return hit_ellipsoid(p, o, d, n);
        case SHELL: return hit_shell(p, o, d, n);
        default: {
            // capsules and cylinders square the distance to the ray's start, and the camera is far
            // off: start just outside the solid, or thin ones come out speckled
            float half = 0.5f * sqrtf((p->b[0]-p->a[0])*(p->b[0]-p->a[0]) + (p->b[1]-p->a[1])*(p->b[1]-p->a[1]) + (p->b[2]-p->a[2])*(p->b[2]-p->a[2]));
            float to[3]; for (int i = 0; i < 3; i++) to[i] = 0.5f * (p->a[i] + p->b[i]) - o[i];
            float skip = dot3(to, d) - half - 1.5f * p->r - 0.5f;
            if (skip < 0) skip = 0;
            float s[3] = { o[0] + d[0]*skip, o[1] + d[1]*skip, o[2] + d[2]*skip };
            float t = p->type == CAPSULE ? hit_capsule(p, s, d, n) : hit_cylinder(p, s, d, n);
            return t < 0 ? -1 : t + skip;
        }
    }
}

// ------------------------------------------------------------------ bounding volume tree
static int build(int start, int count) {
    int id = nnodes++;
    Node *nd = &nodes[id];
    for (int k = 0; k < 3; k++) { nd->lo[k] = 1e30f; nd->hi[k] = -1e30f; }
    for (int i = start; i < start + count; i++) {
        Prim *p = &P[order[i]];
        for (int k = 0; k < 3; k++) { if (p->lo[k] < nd->lo[k]) nd->lo[k] = p->lo[k]; if (p->hi[k] > nd->hi[k]) nd->hi[k] = p->hi[k]; }
    }
    if (count <= 4) { nd->left = nd->right = -1; nd->start = start; nd->count = count; return id; }
    int ax = 0; float ext = -1;
    for (int k = 0; k < 3; k++) if (nd->hi[k] - nd->lo[k] > ext) { ext = nd->hi[k] - nd->lo[k]; ax = k; }
    // sort by centre along the longest axis (insertion sort: a few hundred solids at most)
    for (int i = start + 1; i < start + count; i++) {
        int v = order[i]; float cv = P[v].lo[ax] + P[v].hi[ax]; int j = i - 1;
        while (j >= start && P[order[j]].lo[ax] + P[order[j]].hi[ax] > cv) { order[j+1] = order[j]; j--; }
        order[j+1] = v;
    }
    int half = count / 2;
    int l = build(start, half);
    int r = build(start + half, count - half);
    nodes[id].left = l; nodes[id].right = r; nodes[id].count = 0;
    return id;
}

static inline int box_hit(const Node *nd, const float *o, const float *inv, float tmax) {
    float t0 = 0, t1 = tmax;
    for (int k = 0; k < 3; k++) {
        float a = (nd->lo[k] - o[k]) * inv[k], b = (nd->hi[k] - o[k]) * inv[k];
        if (a > b) { float s = a; a = b; b = s; }
        if (a > t0) t0 = a;
        if (b < t1) t1 = b;
        if (t0 > t1) return 0;
    }
    return 1;
}

// nearest hit (any_hit: stop at the first one closer than tmax)
static float trace(const float *o, const float *d, float tmax, float *n, int *pid, int any_hit) {
    float inv[3]; for (int k = 0; k < 3; k++) inv[k] = 1.0f / (fabsf(d[k]) > 1e-9f ? d[k] : (d[k] < 0 ? -1e-9f : 1e-9f));
    int stack[64], sp = 0; stack[sp++] = 0;
    float best = tmax; int bp = -1; float bn[3] = {0, 0, 1};
    while (sp) {
        const Node *nd = &nodes[stack[--sp]];
        if (!box_hit(nd, o, inv, best)) continue;
        if (nd->count) {
            for (int i = nd->start; i < nd->start + nd->count; i++) {
                float tn[3];
                float t = hit_prim(&P[order[i]], o, d, tn);
                if (t > 0 && t < best) {
                    best = t; bp = order[i]; bn[0] = tn[0]; bn[1] = tn[1]; bn[2] = tn[2];
                    if (any_hit) { *pid = bp; return best; }
                }
            }
        } else { stack[sp++] = nd->left; stack[sp++] = nd->right; }
    }
    if (bp < 0) return -1;
    n[0] = bn[0]; n[1] = bn[1]; n[2] = bn[2]; *pid = bp;
    return best;
}

// ------------------------------------------------------------------ materials
static void lerp3(float *out, const float *a, const float *b, float t) { for (int i = 0; i < 3; i++) out[i] = a[i] + (b[i] - a[i]) * t; }

// The colour at point x (normal n, which a pattern may bump). Returns emission strength.
static float shade_material(const Mat *m, const float *x, float *n, float *col) {
    float s = m->scale > 0 ? m->scale : 1;
    const float *c0 = m->col[0];
    col[0] = c0[0]; col[1] = c0[1]; col[2] = c0[2];
    // texture coordinates on the face: drop the axis the face mostly points along
    float ax = fabsf(n[0]), ay = fabsf(n[1]), az = fabsf(n[2]);
    float u, v;
    if (az >= ax && az >= ay) { u = x[0]; v = x[1]; } else if (ax >= ay) { u = x[1]; v = x[2]; } else { u = x[0]; v = x[2]; }
    float mott = fbm(x[0] * 0.35f, x[1] * 0.35f, x[2] * 0.35f, 3);
    switch (m->pattern) {
    case PAT_PLATES: {
        // armour plates: seams every `scale`, rivets along them, each plate a slightly different shade
        float pu = u / s, pv = v / (s * 0.75f);
        float fu = fractf(pu), fv = fractf(pv);
        float plate = hash3((int)floorf(pu), (int)floorf(pv), 7) - 0.5f;
        for (int i = 0; i < 3; i++) col[i] *= 1.0f + plate * 0.10f;
        float eu = fminf(fu, 1 - fu) * s, ev = fminf(fv, 1 - fv) * s * 0.75f;
        float e = fminf(eu, ev);
        if (e < 0.18f) for (int i = 0; i < 3; i++) col[i] *= 0.62f;
        // rivets in a row just inside the seams
        float rs = 1.6f;
        float ru = fractf(u / rs) - 0.5f, rv = fractf(v / rs) - 0.5f;
        int near_u = eu > 0.35f && eu < 0.75f, near_v = ev > 0.35f && ev < 0.75f;
        if (near_u || near_v) {
            float du = near_u ? (eu - 0.55f) : ru * rs, dv = near_v ? (ev - 0.55f) : rv * rs;
            if (near_u && !near_v) dv = rv * rs; if (near_v && !near_u) du = ru * rs;
            float rr = sqrtf(du * du + dv * dv);
            if (rr < 0.24f) for (int i = 0; i < 3; i++) col[i] *= 1.18f - rr;
        }
    } break;
    case PAT_CAMO: {
        float f = fbm(x[0] / s, x[1] / s, x[2] / s, 4);
        int k = f < 0.42f ? 0 : (f < 0.52f ? 1 : (f < 0.6f ? 2 : 3));
        if (k >= m->ncol) k = m->ncol - 1;
        col[0] = m->col[k][0]; col[1] = m->col[k][1]; col[2] = m->col[k][2];
    } break;
    case PAT_TRACK: {
        // track links running along x: a pitch of `scale`, shifted by p0[0] (the animation phase)
        float f = fractf((x[0] + m->p0[0]) / s);
        float yy = fabsf(x[1]) - m->p0[1];   // distance from the track's centre line (tracks either side)
        float w = m->p0[2];           // the track's half width
        int gap = f < 0.16f;
        int pin = f > 0.42f && f < 0.58f;
        lerp3(col, m->col[0], m->col[1], pin ? 1.0f : 0.0f);
        if (gap) for (int i = 0; i < 3; i++) col[i] = m->col[2][i];
        if (fabsf(yy) < w * 0.16f && f > 0.25f && f < 0.75f) lerp3(col, col, m->col[1], 0.7f);  // the guide horn
        if (fabsf(fabsf(yy) - w) < 0.25f) for (int i = 0; i < 3; i++) col[i] *= 0.7f;
        // grousers raised across the links
        if (n[2] > 0.5f) { float g = sinf(f * 6.2831853f); n[0] += -g * 0.35f; norm3(n); }
    } break;
    case PAT_GRILLE: {
        float f = fractf(u / s);
        if (f < 0.45f) for (int i = 0; i < 3; i++) col[i] = m->col[1][i];
        if (n[2] > 0.5f) { n[0] += (f < 0.45f ? 0.0f : (f < 0.7f ? 0.45f : -0.45f)); norm3(n); }
    } break;
    case PAT_METAL: {
        float st = fbm(u * 0.6f, v * 6.0f, 3.1f, 3);
        for (int i = 0; i < 3; i++) col[i] *= 0.85f + st * 0.3f;
    } break;
    case PAT_SUNBURST: {
        // the seven-pointed sunburst, flat on the face around p0, radius `scale`
        float dx = x[0] - m->p0[0], dy = x[1] - m->p0[1];
        float rr = sqrtf(dx * dx + dy * dy) / s;
        float ang = atan2f(dy, dx) + m->p1[0];
        float spike = fabsf(fractf(ang * 7.0f / 6.2831853f) - 0.5f) * 2.0f;  // 0 at a point's tip
        float edge = 0.42f + (1.0f - spike) * 0.58f;
        if (rr < 0.36f || rr < edge) {
            lerp3(col, c0, m->col[1], 1.0f);
            if (rr < 0.24f) lerp3(col, m->col[1], c0, 0.55f);
        }
    } break;
    case PAT_LENS: {
        float h = clampf(n[2], 0, 1);
        for (int i = 0; i < 3; i++) col[i] = col[i] * (0.6f + 0.6f * h);
    } break;
    case PAT_CLOTH: {
        float f = fbm(x[0] * 1.5f, x[1] * 1.5f, x[2] * 1.5f, 3);
        for (int i = 0; i < 3; i++) col[i] *= 0.8f + f * 0.4f;
        float strap = fractf(x[0] / s);
        if (strap < 0.12f && m->ncol > 1) for (int i = 0; i < 3; i++) col[i] = m->col[1][i];
    } break;
    case PAT_TREAD: {
        // a tyre's chunky tread blocks along x, staggered across it, shifted by p0[0] (the roll)
        float f = fractf((x[0] + m->p0[0]) / s + (fractf(x[1] / 1.6f) < 0.5f ? 0.5f : 0.0f));
        if (f < 0.42f) { for (int i = 0; i < 3; i++) col[i] *= 0.5f; }
        else if (n[2] > 0.5f) { n[0] += (f < 0.55f ? 0.4f : (f > 0.88f ? -0.4f : 0.0f)); norm3(n); }
    } break;
    case PAT_CHAIN: {
        // the Sworn's broken chain inside a circle, flat round p0, radius `scale`
        float dx = (x[0] - m->p0[0]) / s, dy = (x[1] - m->p0[1]) / s;
        float ca = cosf(m->p1[0]), sa = sinf(m->p1[0]);
        float rx = dx * ca + dy * sa, ry = -dx * sa + dy * ca;
        float rr = sqrtf(rx * rx + ry * ry);
        int ink = rr > 0.74f && rr < 0.92f;
        for (int k = -1; k <= 1; k += 2) {
            float lx = (rx - k * 0.3f) / 0.24f, ly = ry / 0.14f;
            float e = sqrtf(lx * lx + ly * ly);
            if (e > 0.62f && e < 1.0f) ink = 1;
        }
        if (fabsf(ry) < 0.035f && fabsf(rx) > 0.52f && rr < 0.74f) ink = 1;  // the chain's ends running to the ring
        if (ink) lerp3(col, c0, m->col[1], 1.0f);
    } break;
    case PAT_SCROLL: {
        // parchment with lines of close writing along x
        float f = fbm(x[0] * 1.2f, x[1] * 1.2f, x[2], 3);
        for (int i = 0; i < 3; i++) col[i] *= 0.85f + f * 0.25f;
        float line = fractf(x[1] / 0.8f);
        float word = fbm(x[0] * 3.0f, floorf(x[1] / 0.8f) * 7.0f, 1.0f, 2);
        if (line > 0.35f && line < 0.65f && word > 0.45f && m->ncol > 1) lerp3(col, col, m->col[1], 0.8f);
    } break;
    case PAT_PAINT: {
        // old paint on armour: faded in patches, streaked and stained, finely scratched
        float fade = fbm(x[0] / s + 3.7f, x[1] / s, x[2] / s, 3) - 0.5f;
        float streak = fbm(u * 0.35f, v * 2.6f, 5.3f, 3) - 0.5f;
        float stain = smooth(0.56f, 0.74f, fbm(x[0] * 0.28f, x[1] * 0.28f + 9.0f, x[2] * 0.28f, 4));
        for (int i = 0; i < 3; i++) col[i] *= 1.0f + fade * 0.45f + streak * 0.22f - stain * 0.28f;
        if (fbm(u * 0.8f + 20.0f, v * 9.0f, 2.2f, 2) > 0.8f) for (int i = 0; i < 3; i++) col[i] *= 1.25f;
    } break;
    default: break;
    }
    if (m->pattern != PAT_GLOW && m->pattern != PAT_LENS)
        for (int i = 0; i < 3; i++) col[i] *= 0.93f + mott * 0.14f;
    // weathering: dust and mud low down, chipped paint, soot and burns
    if (m->dirt > 0) {
        float low = 1.0f - smooth(1.0f, 7.0f, x[2] + (fbm(x[0] * 0.5f, x[1] * 0.5f, 1.7f, 3) - 0.5f) * 4.0f);
        float dust = m->dirt * (0.25f + 0.75f * low) * (0.6f + 0.4f * fbm(x[0] * 0.8f, x[1] * 0.8f, x[2], 2));
        float mud[3] = { 0.30f, 0.26f, 0.20f };
        lerp3(col, col, mud, clampf(dust, 0, 0.85f));
    }
    if (m->wear > 0) {
        float chip = fbm(x[0] * 2.2f, x[1] * 2.2f, x[2] * 2.2f, 3);
        if (chip > 1.0f - m->wear * 0.35f) {
            float steel[3] = { 0.36f, 0.34f, 0.31f };
            lerp3(col, col, steel, 0.8f);
        } else if (chip > 1.0f - m->wear * 0.45f) {
            for (int i = 0; i < 3; i++) col[i] *= 0.8f;  // the dark rim round a chip
        }
        float rust = fbm(x[0] * 0.9f + 11, x[1] * 0.9f, x[2] * 0.9f, 3);
        if (rust > 0.78f - m->wear * 0.1f) { float rc[3] = { 0.32f, 0.17f, 0.08f }; lerp3(col, col, rc, (rust - 0.68f) * 2.0f * m->wear); }
    }
    if (m->burn > 0) {
        float b = m->burn * (0.75f + 0.25f * fbm(x[0] * 0.7f, x[1] * 0.7f, x[2] * 0.7f, 3));
        float charc[3] = { 0.06f, 0.055f, 0.05f };
        lerp3(col, col, charc, clampf(b, 0, 0.92f));
        float r2 = fbm(x[0] * 1.3f + 5, x[1] * 1.3f, x[2] * 1.3f, 3);
        if (r2 > 0.62f) { float rc[3] = { 0.22f, 0.11f, 0.05f }; lerp3(col, col, rc, (r2 - 0.62f) * 2.5f * m->burn); }
    }
    return m->emit;
}

// ------------------------------------------------------------------ the bake
static void cosine_dir(const float *n, float *d) {
    // a random direction round n, weighted towards it
    float r1 = rnd(), r2 = rnd();
    float phi = 6.2831853f * r1, sr = sqrtf(r2);
    float t[3] = { fabsf(n[0]) > 0.9f ? 0.0f : 1.0f, fabsf(n[0]) > 0.9f ? 1.0f : 0.0f, 0 };
    float b1[3] = { n[1]*t[2] - n[2]*t[1], n[2]*t[0] - n[0]*t[2], n[0]*t[1] - n[1]*t[0] }; norm3(b1);
    float b2[3] = { n[1]*b1[2] - n[2]*b1[1], n[2]*b1[0] - n[0]*b1[2], n[0]*b1[1] - n[1]*b1[0] };
    float z = sqrtf(1 - r2);
    for (int i = 0; i < 3; i++) d[i] = b1[i] * cosf(phi) * sr + b2[i] * sinf(phi) * sr + n[i] * z;
}

// Renders W x H pixels, pixel (i, j) centred on world (x0 + (i + .5) px, y0 + (j + .5) px), looking down -z.
// out_rgba: colour (lit by sky and overhead sun only) and coverage; out_nrm: normal (x, y, z) and
// height; out_emit: emission. ss x ss samples a pixel, ao_rays for the sky light, ao_dist how far
// it looks for something blocking the sky.
int render(Prim *prims, int nprims, Mat *mats, int W, int H, float x0, float y0, float px, int ss,
           int ao_rays, float ao_dist, float sun_soft, float *out_rgba, float *out_nrm, float *out_emit, int seed) {
    P = prims; NP = nprims; M = mats;
    if (NP <= 0) return 0;
    order = (int *)malloc(sizeof(int) * NP);
    nodes = (Node *)malloc(sizeof(Node) * NP * 2);
    nnodes = 0;
    for (int i = 0; i < NP; i++) order[i] = i;
    build(0, NP);
    float down[3] = { 0, 0, -1 };
    for (int j = 0; j < H; j++) {
        for (int i = 0; i < W; i++) {
            rng_state = (uint32_t)(seed * 9781 + j * 7919 + i * 104729 + 1) | 1u;
            float acc[4] = { 0, 0, 0, 0 }, nacc[4] = { 0, 0, 0, 0 }, eacc = 0;
            for (int sy = 0; sy < ss; sy++) for (int sx = 0; sx < ss; sx++) {
                float o[3] = { x0 + (i + (sx + rnd()) / ss) * px, y0 + (j + (sy + rnd()) / ss) * px, 500.0f };
                float n[3]; int pid;
                float t = trace(o, down, 1e9f, n, &pid, 0);
                if (t < 0) continue;
                float x[3] = { o[0], o[1], o[2] - t };
                Mat *m = &M[P[pid].mat];
                float col[3];
                float e = shade_material(m, x, n, col);
                // sky light: the share of the hemisphere above the point that's open
                float origin[3] = { x[0] + n[0] * 0.03f, x[1] + n[1] * 0.03f, x[2] + n[2] * 0.03f };
                int open = 0;
                for (int k = 0; k < ao_rays; k++) {
                    float d[3], tn[3]; int hp;
                    cosine_dir(n, d);
                    if (trace(origin, d, ao_dist, tn, &hp, 1) < 0) open++;
                }
                float ao = ao_rays > 0 ? (float)open / ao_rays : 1.0f;
                // sun from overhead, softened (a jittered ray within a small cone)
                float sd[3] = { (rnd() - 0.5f) * sun_soft, (rnd() - 0.5f) * sun_soft, 1 }; norm3(sd);
                float tn[3]; int hp;
                float sun = fmaxf(dot3(n, sd), 0) * (trace(origin, sd, 200, tn, &hp, 1) < 0 ? 1.0f : 0.0f);
                float light = 0.42f * ao + 0.58f * sun * (0.5f + 0.5f * ao);
                // a little sheen on smooth surfaces facing up
                float sheen = m->shine * powf(fmaxf(n[2], 0), 24) * sun;
                for (int c = 0; c < 3; c++) acc[c] += col[c] * (light + e) + sheen;
                acc[3] += 1;
                nacc[0] += n[0]; nacc[1] += n[1]; nacc[2] += n[2]; nacc[3] += x[2];
                eacc += e;
            }
            int idx = j * W + i;
            float k = 1.0f / (ss * ss);
            if (acc[3] > 0) {
                float inv = 1.0f / acc[3];
                out_rgba[idx*4] = acc[0] * inv; out_rgba[idx*4+1] = acc[1] * inv; out_rgba[idx*4+2] = acc[2] * inv;
                out_rgba[idx*4+3] = acc[3] * k;
                float nn[3] = { nacc[0], nacc[1], nacc[2] }; norm3(nn);
                out_nrm[idx*4] = nn[0]; out_nrm[idx*4+1] = nn[1]; out_nrm[idx*4+2] = nn[2]; out_nrm[idx*4+3] = nacc[3] * inv;
                out_emit[idx] = eacc * inv;
            } else {
                out_rgba[idx*4] = out_rgba[idx*4+1] = out_rgba[idx*4+2] = out_rgba[idx*4+3] = 0;
                out_nrm[idx*4] = 0; out_nrm[idx*4+1] = 0; out_nrm[idx*4+2] = 1; out_nrm[idx*4+3] = 0;
                out_emit[idx] = 0;
            }
        }
    }
    free(order); free(nodes);
    return 1;
}
