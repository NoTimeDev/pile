extern void* pile_alloc(unsigned long long);
extern char pile_dealloc(void*);

static char** __pile_cmd_args;
static int __argc;

static int __tmp_strlen_func(char *str) {
    int i = 0;
    while (str[i] != '\0') {
        i++;
    }
    return i;
}

static void __tmp_memcpy(void *dest, const void *src, unsigned long n) {
    unsigned char *d = (unsigned char *)dest;
    const unsigned char *s = (const unsigned char *)src;
    for (unsigned long i = 0; i < n; i++) {
        d[i] = s[i];
    }
}

void* __pile__parse_cmd_args(int argc, char** args){
	__pile_cmd_args = pile_alloc(argc * 8);
	__argc = argc;
	for(int i = 0; i < argc; ++i){
		unsigned long long size = __tmp_strlen_func(args[i]);
		char* curstr = pile_alloc(8 + 1 + size);
		*(unsigned long long*)curstr = size;
		curstr+=8;
		curstr[size] = 0;
		__tmp_memcpy(curstr, args[i], size);
		__pile_cmd_args[i] = curstr;
	}
	return __pile_cmd_args;
}

void __pile__dealloc_cmd_args(){
	for(int i = 0; i < __argc; ++i){
		pile_dealloc(__pile_cmd_args[i]);
	}
	pile_dealloc(__pile_cmd_args);
}
