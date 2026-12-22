/* Deterministic arithmetic probe. The runner inserts unchanged production
   functions at the marker below. Dice use maximum faces, and effects and the
   damage entry point are adapters that record the calculated result. */
#include <dos.h>
#include <stdlib.h>
#include <string.h>
#include "combat.h"
#include "critter.h"
#include "gfx.h"
#include "inv.h"
#include "motion.h"
#include "object.h"
#include "player.h"
#include "sound.h"
#include "sys.h"
#include "ui.h"
static struct Object mobiles[5];
struct Object far *critdata = mobiles;
struct Object far *UsPtr = mobiles + 1;
struct StaticObj far *objdata;
struct Creature Creature[64];
struct ComObj ComObjData[512];
union PlayerStore PlayerDat;
struct Player *player = &PlayerDat.rec;
int16 damage, ddone, hitobj, hitloc, fromwho, targx, targy;
unsigned char power, hitangle, player_weapon;
char criti, missile_hit;
signed char hitz;
static signed char hitz_tab[5] = {5,3,1,7,0};
int16 pTurn, pFPS[3], PlayerTurn = 100, Run_FPS = 1000, Side_FPS = 500, Back_FPS = 250;
int16 MaxPlayerAccel;
static unsigned char applied;
static int effects;
static signed char volume;

/* PRODUCTION_FUNCTIONS */
struct Object far * far Obj_IntTMem(int index) { return index >= 0 && index < 5 ? mobiles+index : 0; }
int far rollem(int dice,int sides) { return dice*sides; }
unsigned char far play_effect(unsigned char a,int b,int c,char d) { volume=d; return 0; }
unsigned char far play_effect_here(unsigned char a,unsigned char b,char c) { volume=c; return 0; }
char far damage_item(struct Object far *a,struct Object far *b,int x,int y,unsigned char d,unsigned char t) { applied=d; return 0; }
unsigned char far put_effect(struct Object far *a,int b,int c,int d,int e,int f,int g) { effects++; return 0; }
void far set_screen_frame(char a,int b) { }
void far set_effect(unsigned char a,char b) { }
void far BagWeight(union Link far *head,int16 far *total) { abort(); }
#ifndef __TURBOC__
void *port_null_far(const char *file,int line) { abort(); return 0; }
int bc_rand(void) { return 0; }
#else
int rand(void) { return 0; }
#endif
#ifdef main
#undef main
#endif
int main(void) {
 static int damages[] = {0,2,12,80,128,129,160,255};
 static unsigned char charges[] = {0,50,100,128,205,230,255};
 static unsigned char armours[] = {0,5,20};
 static unsigned weights[] = {0,345,346,682,683,690,32767U,32768U,65535U};
 static unsigned masses[] = {1,127,255};
 static unsigned quantities[] = {1,255,511};
 static unsigned carried[] = {0,690,65530U};
 int a,b,c,state;
 mobiles[2].id=0x40;
 hitobj=2; fromwho=3; hitloc=0; missile_hit=0;
 for(a=0;a<8;a++) for(b=0;b<7;b++) for(c=0;c<3;c++) {
  damage=damages[a];power=charges[b];Creature[0].armour[0]=armours[c];
  applied=0;effects=0;volume=0;
  do_damage(4);
  printf("combat %d %u %u applied=%u effects=%d volume=%d\n",damages[a],charges[b],armours[c],applied,effects,volume);
 }
 for(state=-1;state<7;state++) for(a=0;a<9;a++) {
  memset(&PlayerDat,0,sizeof(PlayerDat));player->fps=2;player->skills[SKILL_SWIMMING]=30;
  player->weight=weights[a];player->max_weight=690;
  newFPS(state);
  printf("movement %d %u speed=%d,%d,%d turn=%d accel=%d\n",state,weights[a],pFPS[0],pFPS[1],pFPS[2],pTurn,MaxPlayerAccel);
 }
 mobiles[4].id=0x8001;
 for(a=0;a<3;a++) for(b=0;b<3;b++) for(c=0;c<3;c++) {
  ComObjData[1].mass=masses[a];mobiles[4].ol.f.link=quantities[b];
  PlayerDat.rec.weight=carried[c];PlayerDat.rec.max_weight=690;
  printf("inventory %u %u %u mass=%d carry=%u\n",masses[a],quantities[b],carried[c],ItemWeight(mobiles+4),EncumCheck(mobiles+4));
 }
 return 0;
}
