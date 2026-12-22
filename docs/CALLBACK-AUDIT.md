# Callback and native C audit

The five remaining explicit SpellFn casts have been removed. Ally and the wandering
creature check in each game now take all five arguments. UW2's homing dart callback
also takes all five and returns the signed char required by SpellFn. Its result is
always zero. Each table assignment can now be checked by the compiler.

Run the callback check from the repository root.

```sh
python3 tools/callbackcheck.py
```

CI runs it using Clang 18 on Ubuntu 24.04. It compiles the native game source lists,
89 UW1 units and 99 UW2 units, without linking or requiring game data. Incompatible
function pointer assignments are errors. Explicit incompatible casts are compared
against tools/callback-casts.tsv by source file, source type, destination type and
count. Line numbers and expanded typedefs are omitted to tolerate unrelated edits.
Use --list to inspect the current inventory. Review the call sites and update the
inventory when resolving a cast.

The remaining 477 cast warnings are grouped by callback family. These counts
include repeated uses. The inventory records existing debt and does not certify
each call as correct.

| Destination family | Warnings | Review needed |
| --- | --- | --- |
| InputFn | 217 | Integer width, pointer arguments and handlers taking no argument |
| BablFn | 93 | Conversation interpreter dispatch and return values |
| Other unprototyped functions | 42 | Object action and conversation calls |
| ArtMoveFn and ArtAllocFn | 42 | Graphics pointer types and return signedness |
| Other allocation callbacks | 16 | Allocation size and return types |
| SCDEventFn | 14 | Event argument and return types |
| WhoamiFn and equivalent explicit types | 20 | Near pointer representation and unused arguments |
| Other callbacks | 33 | Collision, automap, object actions and graphics |

The web builds enable EMULATE_FUNCTION_POINTER_CASTS. Retain it while incompatible
calls remain. This check covers native game C translation units. It does not check
separate runtime sources or detect every cross-file declaration mismatch. Replacing
one cast with another of the same types in the same file leaves the count unchanged.

## Null pointers and integer conversions

A Clang 21 static analysis pass over both native game source lists reported 11
null dereferences and four possible divisions by zero. These require path analysis,
not automatic guards.

- Four input registration warnings follow a failed realloc. pfatal_code exits, so
  those failure paths do not reach the dereference.
- Four pathfinding division warnings follow a zero-vector guard. The branches
  selecting the major axis exclude a zero denominator.
- Renderer object sorting and conversation heap/string warnings remain candidates
  for targeted recordings and allocation-failure testing.
- Both games' player_affected_by read slots[2] before testing the loop bound.
  UW1 docs/FINDINGS.md already records this DOS behaviour. Changing it requires
  preserving the DOS build and demonstrating the same output.
- The integer conversion scan mostly reports deliberate transitions between DOS
  words and host integers. There were no constant truncation or shift-count
  diagnostics. The UW2 SCHEDULE.C format warning is in an if (0) debug statement.
  The OBJECTS.C always-true address comparison is present in the matched DOS code.

These scans are triage. Existing DOS assumptions should be checked through the
replay dumps and the exact binary gate before any further source changes.

## Conversation heap follow-up

Run `python3 tools/convheapcheck.py` to exercise the actual BABL.C allocators with
synthetic memory. The test includes the source with its native compiler flags and
uses linker section collection to discard unrelated interpreter functions. It
checks allocation spacing, DOS-sized tags, failed oversized requests, full heap
exhaustion, and freeing/reusing a block. It requires no game assets.

The test confirms that UW1's valid free is ignored by its mismatched tag comparison,
while UW2 makes the block available again. The source already documents this UW1
behaviour. The test preserves it. Exhaustion returns null in both games. This is a
unit test of the native allocator, not a DOS replay or a complete conversation test.

Tracing Clang's conversation warnings gives these results.

- Both load_script uninitialised-buffer reports follow open_arc failure.
  pfatal_code exits on that branch, so bab_free cannot receive that buffer.
- Both convert_string null-write reports start with bab_malloc returning null.
  FARNULLTRAP initially substitutes the port's vector-table copy. Later pointer
  calculations use buffer itself. This exhausted-heap path remains a DOS assumption
  requiring a dedicated DOS comparison before changing the interpreter.
- UW2 bab_realloc's null-header warning comes from that same failed allocation
  flowing through add_to. It is not evidence of an independently reachable failure
  with a valid allocated block.

The initial probe covered allocator behaviour only. The follow-up below exercises
text conversion inside a complete conversation.


## Exhausted conversation text conversion

A private instrumented checkout replays each game's existing talk recording. The
converter uses the synthetic message `Heap probe @C1 tail` and its free list is
emptied before the conversion allocation. These injections are confined to the
private test checkout. The shipped talk recording completed without exercising
this substitution, so the result is a forced exhaustion case, not a crash found
in ordinary play.

Before the fix both native games faulted during the full conversation. UW2 faulted
in add_to because the null far pointer's substitute has a real host address while
buffer remains null. Pointer subtraction therefore cannot give DOS's offset zero.
UW1 also faulted after starting conversion with the substituted null pointer.

Two UW2 DOS runs exited with the game's error A004 after reaching the same test
message. UW1 DOS continued through nine conversions and recorded 108 bytes of null
access diagnostics before returning to DOS. It wrote into interrupt-vector memory.
The native guard now reports A004 immediately when conversion's allocation fails.
For UW1 this deliberately replaces DOS memory corruption with a controlled failure.
It does not attempt to make a full conversation succeed without free memory.

The guard is excluded from Turbo C. Each exact DOS binary gate must still pass.
Both corrected native full-conversation tests reported A004 without a host fault.
The focused convstring-oom.c probe includes the production allocator and converter,
checks that plain text still returns directly with a full heap, and expects error
4 for substituted text. Its fatal-error adapter exits with that code. Other
interpreter dependencies are test adapters that fail if the converter uses them
instead of stopping at the failed allocation. This checks the failure boundary,
while the complete instrumented replay establishes the actual game error message.
The growth comparison below covers relocation. Malformed scripts remain a separate investigation topic.


## Renderer object sorting follow-up

The four GAMESORT.C null-link warnings are false positives across the call boundary.
clear_objsort deliberately passes null when only held objects should be drawn.
Obj_PtrTMem returns null for a null link in both games. The loop containing the
flagged reads therefore cannot run for that input. The regression compiles the
actual lookup function from OBJECTS.C together with GAMESORT.C and checks null and
empty lists, objects held for the column, deferred objects and a normal linked list.
Drawing calls are captured by a test adapter with a synthetic camera in pick mode.
Shading and actual rasterisation are outside this test's scope.

An additional boundary test found a native global buffer overflow in both games.
One held object plus a 60-object tile list writes sortdata[60] in set_sds and later
objptrs[60]. The visited counter limits only the tile list, while n includes held
objects. Its increment stops at 60 but the loop continues storing that entry.
AddressSanitizer reports the first out-of-bounds write on the unpatched code.

The native loop now stops when n reaches 60. The test checks that the held object
and the first 59 list objects are drawn once and the remaining object is omitted.
This protects the fixed capacity rather than reproducing DOS's out-of-bounds
writes. The Turbo C source path is unchanged and the exact binary gates still
apply. No overflow was reproduced from a player's recording. The reproduction
uses synthetic valid links and does not establish a particular shipped scene
that reaches this limit.

Run `python3 tools/objsortcheck.py` from the repository root. CI runs it on Linux
with Clang 18 and AddressSanitizer. The compiler uses -fno-common so tentative
array definitions receive sanitizer red zones. The ordinary native and web replay
suites check that existing scenes remain equivalent to DOS.

A second sanitizer test found an overflow in the deferred queues. Each nine-word
queue contains its count plus eight object entries, but DOS allows a ninth object.
On the host the ninth holdtmp entry overruns that global array. A ninth refugees
entry instead overwrites the next row's count. The native capacity is now eight
objects. Overflow candidates follow the existing queue-full path and are drawn
in the current tile. The test queues ten animated objects, verifies that eight
are deferred and two drawn immediately, and checks that all ten are drawn once
after the deferred queue is flushed. The DOS comparison path keeps its original
constant nine so the byte-identical binary gate remains applicable.

## UW2 conversation buffer growth

The growth tests force one relocation, two successive growths and a nested string
substitution. Each input has short literal text before and after the variable.
The first also has a trailing integer substitution. Expected text is constructed
from literal fixture data independently of the converter.

| Case | Output length | Result offset within the heap | Free bytes |
| --- | --- | --- | --- |
| One growth | 325 | 172 | 64159 |
| Two growths | 964 | 524 | 63519 |
| Nested substitution | 327 | 672 | 64159 |

The native probe includes the production BABL.C and runs under AddressSanitizer.
The standalone DOS probe extracts the unchanged allocator, converter and variable
lookup routines from that same file and compiles them with Turbo C++ 1.01. The
fixtures supply string lookup, character-copy operations and the normal far-copy
operation without game assets. They do not run the complete dialogue interpreter.

Two fresh DOS executions agreed with the native probe on every output byte,
result offset, allocation tag, free-list block and free-byte count. There was no
sanitizer finding. Removing the destination update in add_to made the test fail.
Removing the caller's end-pointer refresh also made it fail. These mutation checks
confirm that the test exercises both pointer updates after relocation.

No production fix was needed for these cases. The committed synthetic DOS
transcript is tests/convgrowth.txt. Run `python3 tools/convgrowthcheck.py` from the
repository root to compare the native probe with it. Add `--dos` to compile and
compare two new DOS executions as well, which needs the local Borland toolchain
and DOS runner. Use `--record-dos` to update the reference after reviewing an
intentional change. It writes only after both DOS runs agree with the native
result and the fixture's text assertions pass. CI runs the native comparison.
These bounded cases do not cover near-64K strings, arbitrary recursion or malformed
conversation scripts.

## Combat, movement and inventory integer widths

A DOS/native probe found a remaining difference in both games' do_damage. Turbo C
keeps the low 16 bits of damage times power before shifting right by seven. The
native multiplication kept 32 bits, so assigning the shifted result later did not
restore the DOS result. For example, a synthetic roll of 129 at power 255 against
armour 5 passed damage 251 to damage_item on the unpatched host, while DOS passed
zero after its wrapped intermediate was clamped by the armour check.

The product is now cast to int16 before the shift. That permits negative wrapped
intermediates. The subsequent sound-volume left shifts use uint16 to avoid shifting
a negative signed value in modern C while preserving the same low byte. Shift
sanitization caught the old signed shift, and the corrected probe compares the
sound-volume byte with DOS as well. Both exact binary gates pass with these casts.

The probe extracts unchanged production functions for both compilers. Its dice
adapter returns maximum faces. Damage delivery records the byte that would be
passed to damage_item, and graphics and sound use recording adapters. It is a
calculation test, not a complete fight or a recording of a naturally occurring hit.
No player recording has been captured for these high-roll cases.

| Per-game cases | Coverage | Result |
| --- | --- | --- |
| 168 combat | Eight rolls through 255, seven power values through 255 and three armour values | 21 differed before the product cast, all match afterward |
| 72 movement | Seven movement states and state restoration, with nine carried weights through 65535 and a maximum of 690 | Match DOS using the existing weight-wrap casts |
| 27 inventory | Three stack masses, three quantities through 511 and three carried weights | ItemWeight and EncumCheck match DOS |

Movement uses bounded speed inputs and Swimming 30. Inventory tests stacks, with
container traversal excluded. The probe does not cover the complete physics loop,
random-roll probabilities, every combat branch or recursive container weights.

Run `python3 tools/intwidthcheck.py` to compare native results with the committed
synthetic DOS transcripts. Add `--dos` to compile the same function bodies with
Turbo C++ 1.01 and compare two fresh DOS executions per game. The native probe uses
AddressSanitizer and non-recovering shift checks. CI runs the native comparison
without game assets or the DOS toolchain. The shared routine-extraction helper is
also used by the conversation-growth test, whose comparison still passes.
