#include "GAMESORT.C"
#include <assert.h>
#undef main
__typeof__(loopx) loopx;
__typeof__(quad) quad;
__typeof__(loopy) loopy;
__typeof__(cPlayer) cPlayer;
__typeof__(ComObjData) ComObjData;
__typeof__(PickUp) PickUp;
__typeof__(smooth_base) smooth_base;
__typeof__(smooth_div) smooth_div;
__typeof__(smooth_lowpass) smooth_lowpass;
static struct Object mobiles[256];
static __typeof__(*cPlayer) camera;
static struct Object *drawn[80];
static int count;
void do_obj(struct Object *obj) { assert(count < 80); drawn[count++] = obj; }
#ifdef UW1_TEST
__typeof__(ThePlayer) ThePlayer;
#endif
int cSqRt(int n) { abort(); return 0; }
int main(void) {
 union Link link;
 critdata = mobiles;
 cPlayer = &camera;
 PickUp = 1;
 loopx = 16;
 dirval = 0;
 assert(Obj_PtrTMem(0) == 0);
 do_objsort(0);
 assert(count == 0);
 refugees[16][0] = 1;
 refugees[16][1] = 1;
 clear_objsort();
 assert(count == 1 && drawn[0] == &mobiles[1]);
 count = 0;
 holdtmp[0] = 1;
 holdtmp[1] = 2;
 clear_objsort();
 assert(count == 0 && refugees[16][0] == 1);
 clear_objsort();
 assert(count == 1 && drawn[0] == &mobiles[2]);
 count = 0;
 link.word = 0;
 do_objsort(&link);
 assert(count == 0);
 link.f.index = 1;
 mobiles[1].qn.f.next = 2;
 do_objsort(&link);
 assert(count == 2);
 count = 0;
 refugees[16][0] = 1;
 refugees[16][1] = 100;
 { int i; for (i = 1; i < 60; i++) mobiles[i].qn.f.next = i + 1; }
 mobiles[60].qn.f.next = 0;
 do_objsort(&link);
 assert(count == 60);
 { int i, seen[256] = {0};
   for (i = 0; i < count; i++) seen[drawn[i] - mobiles]++;
   assert(seen[100] == 1 && seen[60] == 0);
   for (i = 1; i < 60; i++) assert(seen[i] == 1);
 }
 /* Nine words hold a count and eight deferred objects. */
 count = 0;
 memset(refugees, 0, sizeof(refugees));
 memset(holdtmp, 0, sizeof(holdtmp));
 dirval = 1;
 ComObjData[0].animated = 1;
 ComObjData[0].radius = 1;
 { int i; for (i = 1; i < 10; i++) mobiles[i].qn.f.next = i + 1; }
 mobiles[10].qn.f.next = 0;
 do_objsort(&link);
 assert(holdtmp[0] == 8 && count == 2);
 clear_objsort();
 clear_objsort();
 assert(count == 10);
 { int i, seen[256] = {0};
   for (i = 0; i < count; i++) seen[drawn[i] - mobiles]++;
   for (i = 1; i <= 10; i++) assert(seen[i] == 1);
 }
 return 0;
}
