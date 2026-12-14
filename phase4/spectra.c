// E1 direct at T/2, upper ties, continuous sine. State persists across chunks.
// Noise is held over the clock. Its reference term multiplies the actual
// DAC1 word during each half. The remaining channels enter x1' additively.
#include <math.h>
#include <stdint.h>

long advance(long start, long n, const double *m, const double *spec,
             const double *noise, int8_t *words, double *s) {
    const double d = spec[0], omega = spec[1], phi = spec[2], amp = spec[3];
    double prev = s[3], x[3] = {s[0], s[1], s[2]};
    for (long i = 0; i < n; ++i) {
        const double theta = omega*(start+i) + phi;
        const double a = amp*sin(theta), b = amp*cos(theta);
        const double v = x[2] - d*prev;
        const double k = fmax(-7., fmin(8., floor(7.5*v)+1.));
        const double code = (2*k-1)/15.;
        words[i] = (int8_t)(2*k-1);
        if (fabs(v) > 16./15.) {
            if (s[4] == 0) s[5] = start+i;
            s[4]++;
        }
        if (start+i && fabs(v) <= 14./15.) {
            const double q = 7.5*v;
            const double distance = fabs(q-nearbyint(q))/7.5;
            if (distance < s[6]) {
                s[6] = distance;
                s[7] = start+i;
            }
        }
        // noise channels in input resistor, amplifier, DAC, reference, source order
        double dc = 0, ref = 0;
        if (noise) {
            const double *z = noise+5*i, *sigma = spec+7;
            dc = sigma[0]*z[0]+sigma[1]*z[1]-sigma[2]*z[2]+sigma[4]*z[4];
            ref = sigma[3]*z[3];
        }
        double next[3];
        for (int j = 0; j < 3; ++j) {
            const double *h = m+8*j;
            next[j] = h[0]*x[0]+h[1]*x[1]+h[2]*x[2]+h[3]*prev+h[4]*code+
                      h[5]*a+h[6]*b+h[7]*dc;
            if (noise)
                next[j] -= ref*((h[7]-spec[4+j])*prev + spec[4+j]*code);
            if (fabs(next[j]) > s[8+j]) s[8+j] = fabs(next[j]);
        }
        prev = code;
        for (int j = 0; j < 3; ++j) s[j] = x[j] = next[j];
        s[3] = code;
        if (!isfinite(x[0]+x[1]+x[2])) s[11] = 2;
        else if (s[8]>32 || s[9]>32 || s[10]>32) s[11] = 1;
        if (s[11]) return i+1;
    }
    return n;
}
