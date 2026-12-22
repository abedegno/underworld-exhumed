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

No new native-only conversation crash was confirmed by this investigation. The
focused probe covers allocator behaviour. Conversation expansion under exhaustion,
UW2 buffer relocation during substitution, and malformed script data remain open
for targeted DOS/native tests. No production conversation code was changed.
