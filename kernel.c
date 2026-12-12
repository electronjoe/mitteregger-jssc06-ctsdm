// Fixed-size inner loop for long records. All nominal maps supplied from Python.
// Row layout is F[0:3], old DAC, new DAC, input sin, input cos, DC.
// No fast-math. The feedback edge and quantizer aperture have separate clocks.
#include <math.h>
#include <stddef.h>

void simulate(long n, const double *m, const double *spec, const double *drive,
              const double *edge, const double *sample, const double *forced,
              double *y, double *summary, double *trace) {
    const double d = spec[0], freq = spec[1], phase = spec[2], dc = spec[3];
    const double w = spec[4], p = spec[5], q = spec[6], r = spec[7];
    const double delay = spec[8], rescue = spec[9];
    double x[3] = {spec[10], spec[11], spec[12]}, prev = spec[13];
    long i;
    for (i = 0; i < n; i++) {
        const double angle = freq*i + phase;
        const double s = drive[i]*sin(angle), c = drive[i]*cos(angle);
        double v = x[2]-d*prev;
        if (sample) {
            // Taylor evaluate the undisturbed CT trajectory about the nominal
            // decision. The NRZ value is prev on either side of this instant.
            double e = sample[i], du = s + dc - prev;
            double v1 = x[1]+q*x[0]-r*prev;
            double v2 = p*x[0]-w*w*x[2]+q*du;
            double v3 = p*du-w*w*v1+q*freq*c;
            v += e*(v1 + e*(v2/2 + e*v3/6));
        }
        double k = fmax(-7., fmin(8., floor(7.5*v)+1.));
        double code = forced ? forced[i] : (2*k-1)/15.;
        y[i] = code;
        if (trace) {
            for(int j=0; j<3; j++) trace[4*i+j] = x[j];
            trace[4*i+3] = v;
        }
        summary[4] += fabs(v)>16./15.;
        if (rescue>0 && fabs(v)>rescue) {
            x[1] = 0.;
            summary[5]++;
        }
        double xn[3];
        for(int j=0; j<3; j++) {
            const double *a = m+8*j+((spec[14] && rescue>0 && fabs(v)>rescue) ? 24 : 0);
            xn[j] = a[0]*x[0]+a[1]*x[1]+a[2]*x[2]+a[3]*prev+a[4]*code+
                    a[5]*s+a[6]*c+a[7]*dc;
        }
        if (edge) {
            // Increment integral of exp(A t) [1,0,r]' from 1-delay-e
            // to 1-delay. Midpoint times sinc, evaluated stably near zero.
            double e=edge[i], z=w*(1-delay-e/2), h=w*e/2;
            double amp = e*(code-prev), f = (h==0) ? 1. : sin(h)/h;
            double a = p/(w*w);
            xn[0] += amp;
            xn[1] += amp*((p-w*w*r)*sin(z)*f/w + q*(cos(z)*f-1));
            xn[2] += amp*(a + f*((r-a)*cos(z)+q*sin(z)/w));
        }
        if (rescue>0 && fabs(v)>rescue) xn[1] = 0.;
        prev = code;
        for(int j=0; j<3; j++) {
            x[j] = xn[j];
            if (!isfinite(x[j]) || fabs(x[j])>summary[j]) summary[j]=fabs(x[j]);
        }
        if (!isfinite(x[0]+x[1]+x[2]) || (!forced && (summary[0]>32 || summary[1]>32 || summary[2]>32))) {
            i++;
            break;
        }
    }
    summary[3]=i;
    for (int j=0; j<3; j++) summary[6+j]=x[j];
}
