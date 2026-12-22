/* Extracted production turning code. Integer square root is exact for these
   short vectors. The angle adapter captures the signed normalized components
   and returns a fixed angle, covering all initial facings and both turn limits. */
#include <stdlib.h>
#include <string.h>
#include "critter.h"
#include "object.h"
#include "sys.h"
static struct Object mobile;
struct Object far *meptr = &mobile;
int16 tdx, tdy;
static struct Object target;
struct Object far *mytarget = &target;
uint32 tdisttsqr;
#ifndef __TURBOC__
void *port_null_far(const char *file, int line) { abort(); return 0; }
#endif
static int16 seenx, seeny;
static int16 angle;
int far cSqRt(int32 v) {
    int root = 0;
    if (v < 0) abort();
    while ((int32)(root+1)*(root+1) <= v) root++;
    return root;
}
int far cAtan2(int x, int y) {
    seenx = x;
    seeny = y;
    return angle;
}
/* PRODUCTION_FUNCTIONS */
#ifdef main
#undef main
#endif
int main(void) {
    static signed char vectors[][2] = {
        {-3,25}, {3,25}, {-3,-25}, {3,-25},
        {-25,3}, {25,3}, {-25,-3}, {25,-3},
        {-1,1}, {1,1}, {-1,-1}, {1,-1},
        {0,25}, {25,0}, {0,-25}, {-25,0},
        {0,0}, {-120,120}, {120,120}, {-120,-120}, {120,-120}
    };
    int i, heading, done;
    for (i=0; i<sizeof(vectors)/sizeof(vectors[0]); i++) {
        tdx=vectors[i][0]; tdy=vectors[i][1];
        tdisttsqr=(int32)tdx*tdx+(int32)tdy*tdy;
        SET_Z(meptr,60);
        SET_Z(mytarget,60+tdy/2);
        printf("aim %d,%d direction=%d spell=%d missile=%d stationary=%d\n",
               tdx,tdy,(int)deltatotheta(tdx,tdy),
               (int)compute_trz_or_try_rather(30,0),
               (int)compute_trz_or_try_rather(12,1),
               (int)compute_trz_or_try_rather(0,1));
        for (heading=0; heading<8; heading++) {
            memset(&mobile,0,sizeof(mobile));
            SET_HEADING(meptr,heading);
            SET_FINEHEAD(meptr,7);
            seenx=seeny=12345;
            angle=heading&1 ? (int16)0x9200 : 0x1200;
            done=turn_real_fine(vectors[i][0],vectors[i][1]);
            printf("vector=%d,%d facing=%d components=%d,%d done=%d heading=%u fine=%u\n",
                tdx,tdy,heading,seenx,seeny,done,(unsigned)OBJ_HEADING(meptr),(unsigned)OBJ_FINEHEAD(meptr));
        }
    }
#ifdef CHECK_HOMING
    check_darts();
#endif
    return 0;
}
