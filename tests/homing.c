/* UW2 only. Feed check_homing one target at a controlled distance. Keep
   horizontal steering constant so the transcript isolates vertical pitch. */
#include "combat.h"
#define CHECK_HOMING
static int16 proj_ycoord, hdist, htarget, projxpos;
struct Object far * far Obj_IntTMem(int index) { if (index != 2) abort(); return &target; }
int far Obj_MemTPtr(struct Object far *obj) { return 2; }
int far get_theta(int sx, int sy, int x, int y) { return 0; }
void far process_area(char count, unsigned char src, SpellFn fn, unsigned char type,
                      char x, char y, char w, char h) {
    fn(0, 0, &target, 0, src);
}
unsigned char far put_effect(struct Object far *o,int a,int b,int c,int d,int e,int f) { return 0; }
#ifdef __TURBOC__
int rand(void) { return 3; }
#else
int bc_rand(void) { return 3; }
#endif
void far check_homing(void);
static void check_darts(void) {
    static int distances[] = {1,11,12,16,23};
    static int heights[] = {-60,-25,-24,-1,0,1,24,25,60};
    int i,j;
    for (i=0;i<5;i++) for (j=0;j<9;j++) {
        memset(&mobile,0,sizeof(mobile));
        memset(&target,0,sizeof(target));
        SET_HOMEX(meptr,10);
        SET_HOMEY(meptr,10);
        SET_HOMEX(mytarget,10);
        SET_HOMEY(mytarget,10+distances[i]/8);
        SET_FINEY(mytarget,distances[i]%8);
        SET_Z(meptr,60);
        SET_Z(mytarget,60+heights[j]);
        SET_PITCH(meptr,16);
        check_homing();
        printf("dart distance=%d height=%d pitch=%d\n",hdist,heights[j],(int)OBJ_PITCH(meptr));
    }
}
