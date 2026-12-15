/* Integer enclosure for the x3 or flash detector, or the disabled control.
   This is a separate implementation from the half-clock simulation in shield.c.
   Signed C11 division truncates toward zero. Each quotient costs <1 grid unit.
   D = A*B = 3e23. See docs/phase-iv-detectors.md for arithmetic budgets. */
#include <stdint.h>
typedef __int128 Z;
#define A ((Z)1000000000000LL)
#define B ((Z)300000000000LL)
#define D (A*B)
#define L (D/15)


static Z mag(Z x) {return x<0 ? -x:x;}
static Z number(const int64_t *b) {return b[0]*A+b[1];}
static int code(Z v) {
    if (v < -14*L) return -15;
    if (v >= 14*L) return 15;
    return 2*(int)((v+14*L)/(2*L))-13;
}

/* r[0]*x+r[1]*y would exceed 128 bits. For r[0]=u*B+v, x=f*A+g,
   r[0]*x = (u*f)*D + (v*x+u*B*g). Evaluate the small remainder exactly. */
static Z row(const Z *r, Z x, Z y, int s, int p, int j, Z force) {
    const Z u=r[0]/B, v=r[1]/B, f=x/A, g=y/A;
    const Z rem=(r[0]%B)*x+u*B*(x%A)+(r[1]%B)*y+v*B*(y%A);
    return u*f+v*g+rem/D + (r[2]*s+r[3]*p+r[4]*j)/15 + force;
}

/* Input tables are coefficient integers split into two signed 64-bit limbs.
   Returns 0 = enclosed horizon, 1 = proved stop, negative = inconclusive. */
int certify(int horizon, int sensor, int milli, int guard, int extra, const int64_t *m, const int64_t *drive,
            int64_t *out) {
    if (horizon<4096 || horizon>134217728 || extra<0 || extra>512) return -9;
    if(sensor<0 || sensor>2 || milli<=0 || milli>32000 ||
       (guard!=32 && guard!=64)) return -9;
    const Z H=milli*(D/1000);
    Z a[21],x=0,y=0;
    for (int i=0;i<21;i++) {
        a[i]=number(m+2*i);
        if (mag(a[i])>10*D) return -8;
    }
    int due=-1, total=0, p=0, clean=0;
    // out order: n, trip count, first trip, closed clocks, over, late first,
    // recovery closed, recovery over, recovery maximum x3 and flash in micro-units,
    // first 24-clock entry end (relative), closures and excursions in clocks 0..23, post-change trips.
    // Plus first crossing of 32, first subsequent return, peak sampled x3
    // and peak sampled flash (conservative magnitudes in millionths).
    Z peak3=0, peakv=0;
    for(int i=0;i<18;i++) out[i]=0;
    out[2]=out[5]=out[14]=out[15]=-1;
    for (int n=0;n<=horizon+extra;n++) {
        out[0]=n;
        if(total < -975 || total>975) return -2;
        const int idx=n>=horizon && extra ? 8096+n-horizon :
                      (n<4096 ? n : 4096+(n-4096)%4000);
        const int64_t *input=drive+10*idx;
        const Z x1=number(input)+(2*total+p)*(D/30);
        const Z r=(Z)(guard==32 ? 268 : 396)*n, e=7*r+2;
        const int above=mag(x1)-1>32*D || mag(x)-r>32*D || mag(y)-7*r>32*D;
        if(above && out[14]<0) out[14]=n;
        if(!above && out[14]>=0 && out[15]<0) out[15]=n;
        if(mag(x1)-1>guard*D || mag(x)-r>guard*D || mag(y)-7*r>guard*D) return 1;
        if(!above && (mag(x1)+1>=32*D || mag(x)+r>=32*D || mag(y)+7*r>=32*D)) return -3;
        if(mag(x1)+1>=guard*D || mag(x)+r>=guard*D || mag(y)+7*r>=guard*D) return -3;
        // The original post-restoration theorem requires the smaller guard.
        if(n>=horizon && extra && above) return -3;
        if(n==horizon+extra) break;
        Z z=y-a[20]*p/15;
        int j=1;
        if(n) {
            j=code(z-e-1);
            if(j!=code(z+e)) return -4;
        }
        const int was_open=due<0;
        const Z sensed=sensor==2 ? z:y, err=sensor==2 ? e:7*r;
        if (n<horizon) {
            if(mag(y)+7*r>peak3) peak3=mag(y)+7*r;
            if(mag(z)+e>peakv) peakv=mag(z)+e;
        }
        if(sensor && (due<0 || n>=due)) {
            const Z limit=due<0 ? H:4*H/5;
            if(mag(sensed)-err>limit) {
                if(due<0) {
                    due=n+4;
                    if(n<horizon) {
                        if(!out[1]) out[2]=n;
                        out[1]++;
                    } else out[13]++;
                }
            } else if(mag(sensed)+err<=limit) due=-1;
            else return -5;
        }
        const int closed=due>=0;
        int over=mag(z)-e>16*L;
        if(!over && mag(z)+e>16*L) return -6;
        if(n<horizon) {
            if(over && !out[4]) out[5]=n;
            out[3]+=closed;
            out[4]+=over;
        } else {
            if(n<horizon+24) { out[11]+=closed; out[12]+=over; }
            clean = !was_open||closed||over ? 0:clean+1;
            if(clean==24 && !out[10]) out[10]=n-horizon+1;
            out[6]+=closed;
            out[7]+=over;
            const int64_t uy=(int64_t)(((mag(y)+7*r)*1000000+D-1)/D);
            const int64_t uv=(int64_t)(((mag(z)+e)*1000000+D-1)/D);
            if(uy>out[8]) out[8]=uy;
            if(uv>out[9]) out[9]=uv;
        }
        const Z *f=a+10*closed;
        const Z u=row(f,x,y,total,p,j,number(input+2+4*closed));
        y=row(f+5,x,y,total,p,j,number(input+4+4*closed));
        x=u;
        total-=j;
        p=j;
    }
    out[16]=(int64_t)((peak3*1000000+D-1)/D);
    out[17]=(int64_t)((peakv*1000000+D-1)/D);
    return 0;
}
