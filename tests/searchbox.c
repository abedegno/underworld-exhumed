/* The edges of find_good_x_and_y's search box (tools/searchboxcheck.py). Each game's
   WORLDEV.C is included unchanged; the map, the test of whether the object fits and the
   object calls are stand-ins, so no game data is needed. The build has UBSan's array bounds
   and shift checks, and stops at the first error.

   The search's result can't show a read outside the visited table: the box refuses the square
   whatever was read. So the sanitizer is what sees the fault, and each case also compares every
   square tried, in order, with a search written another way (model), which also counts the
   steps out of the box on each side: a case that no longer reached its edge would fail. */
#include "WORLDEV.C"
#include <stdio.h>
#undef main
#undef exit

__typeof__(ComObjData) ComObjData;
unsigned char tile_walls[16];
static struct Tile tiles[64][64];
static struct Object thing;
static int asked[256][2], nasked;
static int fit_x, fit_y;                /* the one square where the object fits; -1 none */

enum Side { WEST, SOUTH, EAST, NORTH, SIDES };
static const char *side_names[SIDES] = { "west", "south", "east", "north" };
static const int step[SIDES][2] = { { -1, 0 }, { 0, -1 }, { 1, 0 }, { 0, 1 } };  /* the game's order */

static void fail(const char *what)
{
    fprintf(stderr, "searchbox: %s\n", what);
    exit(2);
}

struct Tile far * far Map_GetAddr(int x, int y)
{
    if (x < 0 || x > 63 || y < 0 || y > 63) fail("a square off the map was asked for");
    return &tiles[x][y];
}

unsigned char far can_place(int item, int index, int x, int y, int z, unsigned char flier, unsigned char range)
{
    if (nasked == 256) fail("the search does not end");
    asked[nasked][0] = x >> 3;
    asked[nasked][1] = y >> 3;
    nasked++;
    return x >> 3 == fit_x && y >> 3 == fit_y;
}

int far Obj_MemTPtr(struct Object far *obj) { return 0; }
struct Object far * far Obj_PtrTMem(union Link far *link) { fail("there are no objects here"); return 0; }
struct Object far * far Obj_Punt(union Link far *head, struct Object far *obj, char force) { fail("there are no objects here"); return 0; }
unsigned char far IsMobElem(struct Object far *obj) { fail("there are no objects here"); return 0; }

static void open_squares(int x0, int y0, int x1, int y1)
{
    int x, y;
    for (x = x0; x <= x1; x++)
        for (y = y0; y <= y1; y++)
            tiles[x][y].type = TILE_OPEN;
}

/* The squares in the order they should be tried, from the box written out, a queue and a map
   of the squares queued; 1 when the last of them is where the object fits. */
static int model(int x, int y, int x0, int y0, int x1, int y1, int want[][2], int *n, int out[SIDES])
{
    static char queued[66][66];
    int i, s, tail = 1, ring_end = 1, in_ring = 0;
    want[0][0] = x;
    want[0][1] = y;
    queued[x + 1][y + 1] = 1;
    for (i = 0; i < tail; i++) {
        if (i == ring_end) {
            ring_end = tail;
            in_ring = 0;
        }
        x = want[i][0];
        y = want[i][1];
        *n = i + 1;
        if (x == fit_x && y == fit_y) return 1;
        if (tiles[x][y].type == TILE_SOLID) continue;
        for (s = 0; s < SIDES; s++) {
            int tx = x + step[s][0], ty = y + step[s][1];
            if (tx < x0 || tx > x1 || ty < y0 || ty > y1) {
                out[s]++;
                continue;
            }
            if (queued[tx + 1][ty + 1]) continue;
            if (++in_ring > 20) fail("a ring of over 20 squares: not what these cases are for");
            queued[tx + 1][ty + 1] = 1;
            want[tail][0] = tx;
            want[tail][1] = ty;
            tail++;
        }
    }
    return 0;
}

/* name, start, the open squares (x0 y0 x1 y1), where the object fits (-1 nowhere), the box it
   should search, and the sides it must step out of */
#pragma pack(push, 8)
static const struct Case {
    const char *name;
    int x, y, open[4], fit[2], box[4], sides;
} cases[] = {
    /* a passage one square wide from the middle, on through each side of the box */
    { "west",  20, 20, { 14, 20, 20, 20 }, { -1, -1 }, { 16, 16, 25, 25 }, 1 << WEST },
    { "south", 20, 20, { 20, 14, 20, 20 }, { -1, -1 }, { 16, 16, 25, 25 }, 1 << SOUTH },
    { "east",  20, 20, { 20, 20, 27, 20 }, { -1, -1 }, { 16, 16, 25, 25 }, 1 << EAST },
    { "north", 20, 20, { 20, 20, 20, 27 }, { -1, -1 }, { 16, 16, 25, 25 }, 1 << NORTH },
    /* open floor all round: every square of the box, and out of all four sides */
    { "all",   20, 20, { 10, 10, 30, 30 }, { -1, -1 }, { 16, 16, 25, 25 }, 15 },
    /* the last square of the box is still found, and the one past it is not */
    { "last",  20, 20, { 10, 10, 30, 30 }, { 25, 25 }, { 16, 16, 25, 25 }, 15 },
    { "past",  20, 20, { 20, 20, 27, 20 }, { 26, 20 }, { 16, 16, 25, 25 }, 1 << EAST },
    /* the map's corners, where the box is moved in: the first step is already out of it */
    { "low",    1,  1, {  1,  1,  3,  1 }, { -1, -1 }, {  1,  1, 10, 10 }, 1 << WEST | 1 << SOUTH },
    { "high",  62, 62, { 60, 62, 62, 62 }, { -1, -1 }, { 58, 58, 62, 62 }, 1 << EAST | 1 << NORTH }
};
#pragma pack(pop)

int main(int argc, char *argv[])
{
    static int want[256][2];
    int out[SIDES] = { 0, 0, 0, 0 };
    int i, n = 0, found, expected;
    int16 nx = -1, ny = -1;
    const struct Case *c = 0;
    if (argc != 2) fail("one case's name");
    /* the build itself: these two must be stopped by the sanitizer */
    if (!strcmp(argv[1], "check-bounds")) {
        uint16 table[10] = { 0 };
        volatile int at = -1;
        volatile int got = table[at];
        return got & 0;
    }
    if (!strcmp(argv[1], "check-shift")) {
        volatile int by = -1;
        volatile int got = 1 << by;
        return got & 0;
    }
    for (i = 0; i < (int)(sizeof cases / sizeof *cases); i++) {
        if (!strcmp(argv[1], "list")) puts(cases[i].name);
        if (!strcmp(argv[1], cases[i].name)) c = &cases[i];
    }
    if (!strcmp(argv[1], "list")) return 0;
    if (!c) fail("no such case");

    open_squares(c->open[0], c->open[1], c->open[2], c->open[3]);
    fit_x = c->fit[0];
    fit_y = c->fit[1];
    expected = model(c->x, c->y, c->box[0], c->box[1], c->box[2], c->box[3], want, &n, out);
    for (i = 0; i < SIDES; i++)
        if (!out[i] != !(c->sides >> i & 1)) fail("the case does not step out of the sides it is for");

    found = find_good_x_and_y(&thing, c->x, c->y, &nx, &ny, 0);
    if (found != expected) fail("found a square where there is none, or none where there is one");
    if (found && (nx != fit_x || ny != fit_y)) fail("another square found");
    if (nasked != n) fail("another number of squares tried");
    for (i = 0; i < n; i++)
        if (asked[i][0] != want[i][0] || asked[i][1] != want[i][1]) fail("another square tried, or in another order");
    printf("%d squares tried, stepped out", n);
    for (i = 0; i < SIDES; i++)
        if (out[i]) printf(" %s %d", side_names[i], out[i]);
    printf(found ? ", found %d %d\n" : ", none found\n", nx, ny);
    return 0;
}
