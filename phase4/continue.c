/* Exploratory binary64 companion to transfer.c. No 32 or 64 termination.
   Evaluate the exact linear half-clock maps (rounded once by Python) in
   the order left-open/right-open, open/closed, closed/open, closed/closed.
   x1 is recomputed from the sine integral and the exact word sum. */
#include <math.h>
#include <stdint.h>
static double dot(const double *a,double x,double y,double z,double p,double j,const double *u) {
    return a[0]*x+a[1]*y+a[2]*z+a[3]*p+a[4]*j+a[5]*u[1]+a[6]*u[2];
}
int observe(int H,int extra,int stem,int period,int pre,int mode,int sensor,
            int delay,int dwell,double h,double d,double k,const double *maps,
            const double *drive,double *out) {
    int p=pre,total=0,on=-1,due=-1,begin=-1;
    double y=0,z=0;
    out[0]=out[1]=out[2]=-1;
    for(int n=0;n<=H+extra;n++) {
        int i=n>=H ? stem+period+(n-H)%period : n<stem ? n:stem+(n-stem)%period;
        const double *u=drive+3*i;
        double x=k*(u[0]+(2*total+p-pre)/30.);
        double v=z-d*p/15.;
        double a=fabs(sensor==0?y:sensor==1?z:v);
        double peak=fmax(fabs(x),fmax(fabs(y),fabs(z)));
        if(!isfinite(x+y+z)||peak>1e12) return -1;
        out[3]=fmax(out[3],fabs(z));
        out[4]=fmax(out[4],peak);
        if(peak>64) out[5]=1;
        if(peak>32){
            if(out[0]<0) out[0]=n;
            if(begin<0) begin=n;
            out[6]=fmax(out[6],n-begin+1);
        } else if(begin>=0) {
            if(out[1]<0) out[1]=n;
            begin=-1;
        }
        if(n<H) out[8]=fmax(out[8],a);
        if(n==H+extra){out[7]=begin>=0;break;}
        int t=2*n,first=0,second=0,reset=0;
        int j=v < -14./15 ? -15 : v>=14./15 ? 15 : 2*(int)floor(7.5*v)+1;
        if(mode==3) {
            if(on>=0) {
                if(t-on>=dwell && a<=.8*h) on=-1;
            } else if(due<0 && a>h) {
                due=t+delay;
                if(out[2]<0) out[2]=due*.5;
            }
            if(due>=0 && due<=t+1){on=due;due=-1;}
            first=on>=0 && on<=t;
            second=on>=0;
        } else if(mode && a>h) {
            reset=1;
            if(out[2]<0) out[2]=n;
            first=second=mode==2;
            y=0;
        }
        const double *m=maps+14*(2*first+second);
        double yn=dot(m,x,y,z,p,j,u);
        z=dot(m+7,x,y,z,p,j,u);
        y=reset?0:yn;
        total-=j;
        p=j;
    }
    return 0;
}
