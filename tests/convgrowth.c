/* Synthetic strings exercise the production UW2 converter and script heap.
   The runner includes BABL.C natively and extracts the same routines for Turbo C.
   String lookup and far-copy adapters supply data without game assets. */
static char far heap[0xfc20];
static char far payload[321];
static char far payload_b[641];
static int16 vars[4];
char far * far get_string(int id) { if (id == 123) return payload;
 if (id == 124) return payload_b;
 if (id == 125) return "n@GS0!";
 abort(); return 0; }
void far pfatal_code(int code) { printf("FATAL %d\n", code); abort(); }
#ifndef __TURBOC__
char *itoa(int value, char *buffer, int radix) {
 if (radix != 10) abort();
 sprintf(buffer, "%d", (int)(int16)value); return buffer;
}
void port_far_copy(void *dst, const void *src, unsigned n) { memmove(dst, src, n); }
void *port_null_far(const char *file, int line) { abort(); return 0; }
#endif
char far * far FindStringDelimiter(char far *s, int c) {
 while (*s && *s != c) s++;
 return *s == c ? s : 0;
}
int far str_len(char far *s) { int n=0; while (*s++) n++; return n; }
char far * far str_copy(char far *dst, char far *src) {
 char far *result=dst; do { *dst++=*src; } while (*src++); return result;
}
void far str_ncopy(char far *dst, char far *src, int n) {
 while (n-- > 0) { *dst++=*src; if (!*src++) break; }
}
#ifdef main
#undef main
#endif
static int check(char *name, char far *input, char *expected, unsigned length) {
 char far *result;
 struct BabBlock far *p;
 long freebytes=0;
 unsigned i;
 for(i=0;i<sizeof(heap);i++) heap[i]=(char)0xa5;
 ovr095_0(heap); mem=vars;
 result=convert_string(input);
 if(str_len(result)!=length) { puts("BAD LENGTH"); return 1; }
 for(i=0;i<=length;i++) if(result[i]!=expected[i]) { puts("BAD TEXT"); return 1; }
 if(result==heap+8) { puts("BUFFER DID NOT MOVE"); return 1; }
 printf("case=%s\ntext=",name);
 for(i=0;i<length;i++) putchar(result[i]); putchar('\n');
 printf("length=%u offset=%ld tag=%u\n",length,(long)(result-heap),tag_check(result,0));
 for(p=free_list,i=0;p && i<100;p=p->next,i++) {
  printf("free=%ld,%ld\n",(long)((char far *)p-heap),(long)p->size);
  freebytes+=p->size;
 }
 if(p) { puts("CYCLIC FREE LIST"); return 1; }
 printf("freebytes=%ld blocks=%u\n",freebytes,i);
 return 0;
}
int main(void) {
 static char expected[1100];
 unsigned i;
 for(i=0;i<320;i++) payload[i]='S'; payload[320]=0;
 for(i=0;i<640;i++) payload_b[i]='B'; payload_b[640]=0;
 vars[0]=123;vars[1]=124;vars[2]=125;
 expected[0]='P';memset(expected+1,'S',320);strcpy(expected+321," T7.");
 if(check("one growth", "P@GS0 T@C7.", expected,325)) return 1;
 expected[0]='A';memset(expected+1,'S',320);expected[321]='|';
 memset(expected+322,'B',640);strcpy(expected+962," Z");
 if(check("two growths", "A@GS0|@GS1 Z", expected,964)) return 1;
 strcpy(expected,"Rn");memset(expected+2,'S',320);strcpy(expected+322,"! end");
 if(check("nested", "R@GS2 end", expected,327)) return 1;
 return 0;
}
