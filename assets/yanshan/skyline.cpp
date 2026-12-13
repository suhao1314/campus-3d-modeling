// Camera-tracked 3:1 sunset backplate. Input is a stream of straight-alpha EEVEE frames.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
#include <vector>
#include <cstdint>
using namespace std;
using byte8=unsigned char;
constexpr int W=1920,H=1080,N=2172,M=724;
static byte8 plate[M][N][3],fg[H][W][4],dst[H][W][3];
static inline double smooth(double x){x=clamp(x,0.,1.);return x*x*(3-2*x);}
static inline float mix(float x,float y,float a){return x+(y-x)*a;}
static inline float skyPixel(int u,int v,int c,float dx,float dy){
    return mix(mix(plate[v][u][c],plate[v][u+1][c],dx),mix(plate[v+1][u][c],plate[v+1][u+1][c],dx),dy);
}
int main(int argc,char **argv){
    if(argc!=3)return 1;
    auto fp=fopen("work/refsky.rgb","rb");
    if(!fp||fread(plate,1,sizeof plate,fp)!=sizeof plate)return 2;
    fclose(fp);
    auto views=fopen("work/projection.dat","r");
    if(!views)return 3;
    int k; double lens,shift,yaw,pitch,roll;
    while(fscanf(views,"%d%lf%lf%lf%lf%lf",&k,&lens,&shift,&yaw,&pitch,&roll)==6){
        if(k<atoi(argv[1]) || k>atoi(argv[2]))continue;
        if(fread(fg,1,sizeof fg,stdin)!=sizeof fg)return 4;
        double focus=W*lens/36.;
        double h=540+shift*W+tan(pitch)*focus;
        double zoom=lens/24.;
        double center=1086+1000*yaw;
        double vbase=683;
        if(k<=160){
            // Native pixel spacing at the clay-to-sunset cut.
            center=1064+1040*(yaw+.025);
            zoom+=.23*smooth((k-145)/15.);
            vbase=672;
            if(k==121){center=1064;h=656;zoom=1;roll=0;}
        }else if(k<=220){
            center=1064+940*(yaw+.025);
            zoom=1.145+(lens-24)*.027;
            vbase=685;
        }else if(k<=260){
            center=1120+700*yaw;
            zoom=1.60+(lens-32)*.023;
        }else if(k<=300){
            center=1480+490*(yaw-2.27);
            zoom=2.06;
        }else if(k<=340){
            if(yaw>0)yaw-=6.28318530718;
            center=962+530*(yaw+2.42);
            zoom=1.83;
        }else if(k<=380){
            center=1090+535*(yaw+1.23);
            zoom=1.47+.12*smooth((k-369)/11.);
        }else if(k<=400){
            center=1040+510*(yaw+.64);
            zoom=1.49+(lens-28)*.03;
        }else{
            center=1060+490*(yaw+1.04);
            zoom=1.53+(lens-28)*.03;
        }
        double cs=cos(roll),sn=sin(roll);
        // Keep the entire moving frame within the bounds of the photograph.
        zoom=max(zoom,(h*cs+960*abs(sn))/(vbase-3));
        double span=(960*cs+abs(sn)*max(abs(h),abs(1080-h)))/zoom;
        zoom=max(zoom,span*zoom/1083.);
        span=(960*cs+abs(sn)*max(abs(h),abs(1080-h)))/zoom;
        center=clamp(center,span+1,N-2-span);
        int clipped=0;
        for(int y=0;y<H;y++)for(int x=0;x<W;x++){
            float a=fg[y][x][3]/255.f;
            const double dy=y-h,dx=x-960;
            double sy=vbase+(-sn*dx+cs*dy)/zoom;
            double sx=center+(cs*dx+sn*dy)/zoom;
            if(a<.999 && (sy<0||sy>M-1||sx<0||sx>N-1))clipped++;
            sy=clamp(sy,0.,M-1.00001);
            sx=clamp(sx,0.,N-1.00001);
            int i=(int)sx,j=(int)sy;
            // Keep the lit campus warm and bring foreground peaks down below the luminance of the distant ridges.
            float ridge=0,beam=0,lower=0;
            if(k<=160 && a>0){
                double hdist=(-sn*dx+cs*dy)/zoom;
                double sunOff=(sx-895.)/311.;
                float light=1.f/(1.f+sunOff*sunOff);
                float fromPeak=smooth((hdist+90.)/70.);
                ridge=(1-smooth((hdist-6)/112.))*fromPeak*.89;
                lower=(1-smooth((hdist-52)/136.))*fromPeak*.9;
                beam=light*(1-smooth((hdist+10)/210.))*fromPeak;
            }
            for(int c=0;c<3;c++){
                float fgval=fg[y][x][c];
                if(k<=160){
                    float t=(c==0?.35f:c==1?.39f:.26f)*ridge+(c==0?.065f:c==1?.165f:.015f)*(lower-ridge);
                    float glow=(c==0?55.f:c==1?18.f:3.f)*beam;
                    fgval=fgval*(1-t)+(c==2?10.f*lower:0)+glow;
                }
                float col=fgval;
                if(a<1)col=mix(skyPixel(i,j,c,sx-i,sy-j),fgval,a);
                dst[y][x][c]=(byte8)clamp(col+.5f,0.f,255.f);
            }
        }
        fprintf(stderr,"%d %.5f %.3f %.3f %d\n",k,zoom,center,h,clipped);
        if(fwrite(dst,1,sizeof dst,stdout)!=sizeof dst)return 5;
    }
    return 0;
}
