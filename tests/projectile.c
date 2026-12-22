/* Synthetic mobile objects, fixed direction components and flat ground.
   Use the real motion setup, collision scan, vertical targeting and reflection. */
#include <stdlib.h>
#include <string.h>
#include "combat.h"
#include "critter.h"
#include "items.h"
#include "map.h"
#include "motion.h"
#include "object.h"
#include "player.h"
#include "sys.h"

static struct Object objects[16];
static struct Tile patch[192];
static struct Phys shot;
struct StaticObj far *objdata = (struct StaticObj far *)&objects[15];
struct ComObj ComObjData[512];
struct Collision oCollisions[8];
struct MotionCalc Ppd;
struct MotionCalc near *curP;
struct Phys near *CP = &shot;
struct MotionParams MP;
int16 XP, YP;
static char xlow, xhigh, ypos, ylow, yhigh, pos_x;
static unsigned char targ_ceil;

int far Obj_MemTPtr(struct Object far *obj) { return 1; }
struct Object far * far Obj_IntTMem(int index) {
    if (index < 1 || index >= 15) abort();
    return &objects[index];
}
struct Object far * far Obj_PtrTMem(union Link far *link) {
    return Obj_IntTMem(link->f.index);
}
struct Tile far * far Map_GetAddr(int x, int y) {
    if (x != 10 || y != 10) abort();
    return &patch[65];
}
void far TerrainCheck(unsigned char range) { Ppd.top = Ppd.floor = 2; }
int far get_home_tile(void) { return 2; }
void far cSinCos(int angle, int16 *x, int16 *y) {
    *x = angle & 0x8000 ? -23170 : 23170;
    *y = angle & 0x4000 ? -23170 : 23170;
}

#ifndef __TURBOC__
int bc_rand(void) { abort(); return 0; }
#endif

/* PRODUCTION */
#ifdef main
#undef main
#endif

static void fire(int item, int pitch, int speed, int bounce, int angle, int count) {
    struct Object *p = &objects[1];
    int i, reflected;
    memset(&shot, 0, sizeof shot);
    memset(&MP, 0, sizeof MP);
    memset(&Ppd, 0, sizeof Ppd);
    MP.vel = shot.vel;
    MP.pos = &Ppd.x;
    p->id = item;
    p->heading = angle;
    p->goal_word = p->attitude_word = 10 * 256;
    p->b0F = 20 * 8;
    p->b13 = speed | (item == ITEM_ARROW_12 ? 128 : 0);
    SET_PITCH(p, pitch);
    ComObjData[item].height = 2;
    ComObjData[item].radius = 1;
    ComObjData[item].bounce = bounce;
    ComObjData[32].height = 4;
    ComObjData[32].touch = 1;
    patch[65].objects.f.index = count ? 2 : 0;
    for (i = 0; i < count; i++) {
        struct Object *target = &objects[i+2];
        target->id = 32;
        SET_Z(target, 6 + (i * 13) % 32);
        target->qn.link.f.index = i+1 < count ? i+3 : 0;
    }
    get_phys_data(p, CP);
    CP->time = 8;
    if (!space_to_motion(1, 1)) abort();
    if (!CP->vel[2]) {
        ObjectCheck(0, 0);
        set_targz(1);
    }
    if (Ppd.found != count || Ppd.found > 8) abort();
    printf("%d p%d s%d b%d h%d v%d,%d,%d step%d,%d,%d hits%d,%d,%d z%d,%d ",
           item,pitch,speed,bounce,angle,CP->vel[0],CP->vel[1],CP->vel[2],
           MP.step[0],MP.step[1],MP.step[2],Ppd.found,Ppd.first,Ppd.count,MP.targz,MP.hit);
    reflected = rehead(0x2000);
    printf("bounce%d,%u,%d,%d,%d\n",reflected,(unsigned)(uint16)CP->heading,
           CP->speed,CP->vel[2],(int16)CP->impact);
}

int main(void) {
    int i;
    for (i = 0; i < 32; i++) {
        fire(ITEM_ARROW_12, i, 16, i % 16, 32 + 64 * (i % 4), 8);
        fire(0x14, i, 96, i % 16, 32 + 64 * (i % 4), i % 9);
    }
#ifndef __TURBOC__
    patch[65].objects.f.index = 2;
    for (i = 2; i <= 10; i++) {
        objects[i].id = 32;
        objects[i].qn.link.f.index = i == 10 ? 0 : i+1;
    }
    ObjectCheck(0, 0);
    if (Ppd.found != 8) abort();
    for (i = 0; i < 8; i++)
        if (oCollisions[i].link.f.index != i+2) abort();
    patch[65].objects.f.index = 0;
    ObjectCheck(0, 0);
    if (Ppd.found) abort();
#endif
    return 0;
}
