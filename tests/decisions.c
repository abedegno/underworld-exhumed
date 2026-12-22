/* Run production decisions with fixed dice and visibility. Capture requests
   for combat actions without executing damage, animation or pathfinding. */
#include <stdlib.h>
#include <string.h>
#include "combat.h"
#include "critter.h"
#include "items.h"
#include "map.h"
#include "object.h"
#include "player.h"
#include "sys.h"

static struct Object actor, target;
static struct Player state;
struct Player *player = &state;
struct Object far *meptr = &actor, far *mytarget;
struct Creature Creature[NUM_CREATURES];
struct Creature near *mycst = &Creature[0];
struct ComObj ComObjData[512];
int16 PlayerLevel = 1, tdx, tdy, myxpost, myypost;
uint16 txpost, typost, tdistsqr;
uint32 tdisttsqr;
unsigned char txpos, typos, myxpos, myypos, myzpos, myxhome, myyhome;
unsigned char aligned, myoldspeed, myoldheading, myoldfacing;
unsigned char control = 1, seq_len = 4;
signed char tzpos;

static int roll, clear_path, actions;
#undef rand
#define rand() (roll)
#ifndef __TURBOC__
void *port_null_far(const char *file, int line) { abort(); return 0; }
#endif
struct Object far * far Obj_IntTMem(int i) {
    if (i != 1) abort();
    return &target;
}
unsigned char far line_of_sight(int x, int y, int z, int a, int b, int c) {
    return clear_path;
}
unsigned char far crit_attack(unsigned dist) { actions |= 1; return 1; }
void far crit_offense_find_target(unsigned char x, unsigned char y, unsigned char how) {
    actions |= 2;
}
void far crit_flee(void) { actions |= 4; }
unsigned char far crit_magik_attack(void) { actions |= 8; return 1; }
unsigned char far crit_missile_attack(void) { actions |= 16; return 1; }
#ifdef LEVEL_TYBAL
char far maybe_cast_defensive_spell(void) { return 0; }
#else
unsigned char far maybe_cast_defensive_spell(void) { return 0; }
#endif

/* PRODUCTION */
#ifdef main
#undef main
#endif

static void place(int dx, int dy) {
    int x, y;
    memset(&actor, 0, sizeof actor);
    memset(&target, 0, sizeof target);
    memset(mycst, 0, sizeof *mycst);
    myxpos = myypos = 4;
    myxpost = myypost = 32;
    x = myxpost + dx;
    y = myypost + dy;
    target.id = 0x7f;
    target.hp = 1;
    SET_HOMEX(&target, x / 8);
    SET_HOMEY(&target, y / 8);
    SET_FINEX(&target, x & 7);
    SET_FINEY(&target, y & 7);
    SET_GTARG(meptr, 1);
    if (!set_up_target() || tdx != dx || tdy != dy) abort();
}

static void decide(int dx, int dy, int mode) {
    int offense, defense, i;
    place(dx, dy);
    mycst->caster = mode == 1;
    mycst->b2D_0 = mode == 1;
    mycst->arms[0].item = mode == 2 ? 0x12 : 0;
    actions = 0;
    crit_offense();
    offense = actions;
    actions = 0;
    crit_defense();
    defense = actions;
    SET_HEADING(meptr, 7);
    SET_SPEED(meptr, 0);
    check_out_player();
    printf("target %d %d mode%d d%u off%d def%d face%d avoid",dx,dy,mode,
           (unsigned)tdisttsqr,offense,defense,OBJ_HEADING(meptr));
    for (i=0; i<8; i++) printf(" %d",crit_avoid_player(i*32,10));
    putchar('\n');
}

int main(void) {
    static int delta[][2] = {{0,0},{9,0},{10,0},{11,0},{12,0},{24,0},{-18,-1},
                              {255,0},{256,0},{256,9},{256,10},{256,11},{256,12},
                              {256,16},{256,17},{257,0},{180,183},{470,470}};
    static int hp[] = {0,7,8,16,32,48,49,64};
    static int turn[] = {0,31,32,63,64,127,128,192,193,224,225,255};
    int i, j, found;
    unsigned char x, y;
    for (i=0; i<sizeof delta/sizeof delta[0]; i++)
        for (j=0; j<3; j++) decide(delta[i][0],delta[i][1],j);
    Creature[63].noise = Creature[63].visibility = 8;
    for (i=1; i<=10; i++) {
        place(0,8*i);
        mycst->sight = 14;
        mycst->hearing = 8;
        for (clear_path=0; clear_path<2; clear_path++) {
            printf("sense %d %d",i,clear_path);
            for (j=0; j<8; j++) {
                SET_HEADING(meptr,j);
                SET_B19_0(meptr,0);
                found = target_found(&x,&y);
                if (x != txpos || y != typos) abort();
                printf(" %d/%d",found,OBJ_B19_0(meptr));
            }
            putchar('\n');
        }
    }
    for (i=0; i<sizeof hp/sizeof hp[0]; i++) {
        printf("flee %d",hp[i]);
        for (roll=0; roll<4; roll++)
            for (j=0; j<=15; j+=5)
                printf(" %d/%d",should_i_flee(64,hp[i],j,32),should_i_flee(64,hp[i],j,33));
        putchar('\n');
    }
    place(0,8);
    mycst->avghit = 64;
    mycst->b1C_0 = 8;
    actor.hp = 32;
    for (i=0; i<4; i++) {
        SET_ATTITUDE(meptr,i);
        printf("danger %d %d",i,acceptable_danger());
        PlayerLevel = 6;
        actor.whoami = 0x16;
        printf(" %d\n",acceptable_danger());
        PlayerLevel = 1;
    }
    for (i=2; i<=4; i++) {
        SET_GOAL(meptr,i);
        critter_set_goal(5,9);
        printf("goal %d %d %d %d",i,OBJ_GOAL(meptr),OBJ_GTARG(meptr),OBJ_OLDGOAL(meptr));
        critter_discard_goal();
        printf(" %d %d %d\n",OBJ_GOAL(meptr),OBJ_GTARG(meptr),OBJ_OLDGOAL(meptr));
    }
    myoldheading = myoldfacing = 240;
    myoldspeed = 3;
    for (aligned=0; aligned<2; aligned++)
        for (i=0; i<sizeof turn/sizeof turn[0]; i++) {
            actor.heading = myoldheading + turn[i];
            SET_HEADING(meptr,actor.heading >> 5);
            SET_FINEHEAD(meptr,actor.heading);
            SET_SPEED(meptr,3);
            constrain_movement();
            printf("turn %d %d %d %d %d\n",aligned,turn[i],actor.heading,
                   OBJ_HEADING(meptr)*32+OBJ_FINEHEAD(meptr),OBJ_SPEED(meptr));
        }
    return 0;
}
