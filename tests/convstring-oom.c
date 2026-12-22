#include "BABL.C"
#undef main
/* The allocator and convert_string are production code. Other interpreter paths
   must remain unused when the very first allocation fails. */
int main(void) {
 char plain[] = "Text without substitution";
 free_list = 0;
 if (convert_string(plain) != plain) return 96;
 convert_string("Heap probe @C1 tail");
 return 99;
}
void pfatal_code(int code) { _Exit(code == 4 ? 4 : 98); }
void *port_null_far(const char *file, int line) { _Exit(97); return 0; }
char *get_string(int id) { abort(); return 0; }
char *itoa(int value, char *buffer, int radix) { abort(); return 0; }
void port_far_copy(void *dst, const void *src, unsigned n) { abort(); }
void *port_null_far_record(const char *layout, unsigned size, const char *file, int line) { abort(); return 0; }

char *FindStringDelimiter(char *text, int delimiter) { return strchr(text, delimiter); }
int str_len(char *text) { return (int)strlen(text); }
char *str_copy(char *dst, char *src) { abort(); return 0; }
void str_ncopy(char *dst, char *src, int count) { abort(); }
