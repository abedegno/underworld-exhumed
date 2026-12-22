/* Synthetic terrain, no inventory objects. Both compilers run the production
   traversal and search code with identical maps and movement parameters. */
#include <stdlib.h>
#include <string.h>
#include "combat.h"
#include "critter.h"
#include "event.h"
#include "gfx.h"
#include "map.h"
#include "motion.h"
#include "object.h"
#include "player.h"
#include "sys.h"

static struct Tile far tiles[64][64];
static struct Handler handler;
static struct Creature actor;
struct Handler near *tp_act = &handler;
struct Creature near *mycst = &actor;
struct Object far *meptr;
struct ComObj ComObjData[512];
unsigned char far stdat[0x5000];
int16 PlayerLevel = 1;
unsigned char myheight = 24;
unsigned char pathlen;
static unsigned char cur_danger, jump;
#ifdef TXM_FLOORS
uint16 TxmTerr[TXM_FLOORS];
#else
uint16 TxmTerr[64];
#endif
struct Tile far * far Map_GetAddr(int x, int y) {
    if (x < 0 || x >= 64 || y < 0 || y >= 64) abort();
    return &tiles[x][y];
}
void far mem_set(void far *p, int value, int count) {
    unsigned char far *b = p;
    while (count--) *b++ = value;
}
struct Object far * far Obj_PtrTMem(union Link far *link) { abort(); return 0; }
int far checkLock(struct Object far *who, struct Object far *door, int key) { abort(); return 0; }

/* PRODUCTION */
#ifdef main
#undef main
#endif

static void route(int x, int y, int dx, int dy, int search) {
    int i, result, n;
    pathlen = 0;
    result = search ? flood_path(x,y,0,x+dx,y+dy,0,0) : beeline(x,y,x+dx,y+dy);
    printf("%s %d,%d result=%d ",search ? "flood" : "direct",dx,dy,result);
    if (result == 1) {
        n = search ? pathlen : pathlen-1;
        if (pathsq[n].x != x+dx || pathsq[n].y != y+dy) abort();
        for (i=1; i<=n; i++) {
            int a = pathsq[i].x - pathsq[i-1].x;
            int b = pathsq[i].y - pathsq[i-1].y;
            if (abs(a)+abs(b) != 1 || tiles[pathsq[i].x][pathsq[i].y].type == 0) abort();
            putchar(a ? (a>0 ? 'E':'W') : (b>0 ? 'N':'S'));
        }
    } else putchar('-');
    putchar('\n');
}

int main(void) {
    static int delta[][2] = {{0,0},{1,0},{0,1},{4,4},{4,-4},{-4,4},{-4,-4},
        {7,3},{7,-3},{-7,3},{-7,-3},{3,7},{3,-7},{-3,7},{-3,-7},
        {9,0},{10,0},{11,0},{10,10},{11,11},{-10,0},{0,-11}};
    static int ranges[] = {31,32,33,39,40,41};
    int i,x,y,dx,dy;
    handler.noclimb = 0x1000;
    for (x=1;x<63;x++) for (y=1;y<63;y++) tiles[x][y].type = 1;
    for (i=0;i<sizeof(delta)/sizeof(delta[0]);i++) {
        dx=delta[i][0]; dy=delta[i][1];
        route(30,30,dx,dy,0);
        if (dx || dy) route(30,30,dx,dy,1);
        printf("sight %d,%d ",dx,dy);
        for (x=0;x<8;x++)
            putchar('0'+line_of_sight(240+x,247-x,64,240+x+8*dx,247-x+8*dy,16));
        putchar('\n');
    }
    for (i=0;i<6;i++) route(10,30,ranges[i],0,1);
    route(14,14,31,31,0);
#ifndef __TURBOC__
    /* The starting square uses one entry. At 63 squares the next
       diagonal must fail cleanly and leave the path reusable. */
    if (beeline(14,14,46,46) != 0 || pathlen != 63) abort();
    if (beeline(14,14,15,14) != 1 || pathlen != 2) abort();
#endif
    for (i=0;i<10;i++) {
        tiles[32][30].type=i;
        printf("tile %d sight=%d/%d\n",i,(int)line_of_sight(244,244,32,276,244,32),
               (int)line_of_sight(276,244,32,244,244,32));
        route(30,30,4,0,0);
        route(30,30,4,0,1);
    }
    tiles[32][30].type=1;
    for (i=0;i<=8;i++) {
        tiles[32][30].height=i;
        printf("floor %d sight=%d/%d/%d\n",i,(int)line_of_sight(244,244,32,276,244,32),
               (int)line_of_sight(244,244,16,276,244,64),
               (int)line_of_sight(244,244,64,276,244,16));
        route(30,30,4,0,0);
        route(30,30,4,0,1);
    }
    for (y=1;y<63;y++) tiles[32][y].type=0;
    route(30,30,4,0,1);
    tiles[32][33].type=1;
    route(30,30,4,0,1);
    return 0;
}
