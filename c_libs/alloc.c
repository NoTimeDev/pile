#include <stdio.h>

typedef char o_bool;
typedef unsigned long long o_size_t;
//#define NULL ((void*)0)
#define true 1 
#define false 0 

typedef struct BLOCK_METAINFO BLOCK_METAINFO;
typedef struct PAGE_METAINFO PAGE_METAINFO;

struct BLOCK_METAINFO {
	o_bool freed;	 
	o_size_t size;
	BLOCK_METAINFO* next;
} __attribute__((aligned(16)));

struct PAGE_METAINFO{
	o_size_t size;
	o_size_t pos;
	PAGE_METAINFO* next;
} __attribute__((aligned(16)));

static BLOCK_METAINFO* bins[128] = {0};
static PAGE_METAINFO* page_head = NULL;

#define PAGESIZE 4096 
#define ALIGNMENT 16 
#define MAX_BINSIZE (1048576*2)




#define SYS_MMAP   9
#define SYS_MUNMAP 11

#define PROT_READ  1
#define PROT_WRITE 2
#define MAP_FAILED (void*)-1

#define MAP_PRIVATE 2
#define MAP_ANONYMOUS 0x20

static void *m_mmap(void *addr, o_size_t length, int prot, int flags, int fd, o_size_t offset) {
    void *result;
    __asm__ volatile (
        "movq %1, %%rax\n\t"
        "movq %2, %%rdi\n\t"
        "movq %3, %%rsi\n\t"
        "movq %4, %%rdx\n\t"
        "movq %5, %%r10\n\t"
        "movq %6, %%r8\n\t"
        "movq %7, %%r9\n\t"
        "syscall\n\t"
        "movq %%rax, %0"
        : "=r"(result)
        : "i"(SYS_MMAP),
          "r"(addr),
          "r"(length),
          "r"((o_size_t)prot),
          "r"((o_size_t)flags),
          "r"((o_size_t)fd),
          "r"((o_size_t)offset)
        : "rax", "rdi", "rsi", "rdx", "r10", "r8", "r9"
    );
    return result;
}

static int m_munmap(void *addr, o_size_t length) {
    long ret;
    __asm__ volatile (
        "movq %1, %%rax\n\t"
        "movq %2, %%rdi\n\t"
        "movq %3, %%rsi\n\t"
        "syscall\n\t"
        "movq %%rax, %0"
        : "=r"(ret)
        : "i"(SYS_MUNMAP),
          "r"(addr),
          "r"(length)
        : "rax", "rdi", "rsi"
    );
    return (int)ret;
}

static o_bool __alloc_block(o_size_t size){
	void* mem = m_mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);	
	if(mem == MAP_FAILED) return 0;
	PAGE_METAINFO* info = (PAGE_METAINFO*)mem;
	info->size = size - sizeof(PAGE_METAINFO);
	info->pos = 0;
	info->next = page_head;
	page_head = info;
	return true;
}

static inline o_size_t align_up(o_size_t x, o_size_t align) {
    return (x + align - 1) / align * align;
}

#define largebin_index_64(sz)                                                \
  (((((unsigned long) (sz)) >> 6) <= 48) ?  48 + (((unsigned long) (sz)) >> 6) :\
   ((((unsigned long) (sz)) >> 9) <= 20) ?  91 + (((unsigned long) (sz)) >> 9) :\
   ((((unsigned long) (sz)) >> 12) <= 10) ? 110 + (((unsigned long) (sz)) >> 12) :\
   ((((unsigned long) (sz)) >> 15) <= 4) ? 119 + (((unsigned long) (sz)) >> 15) :\
   ((((unsigned long) (sz)) >> 18) <= 2) ? 124 + (((unsigned long) (sz)) >> 18) :\
   126)

#define smallbin_index(sz) sz >> 4 


void* pile_alloc(o_size_t size){
	if(!size){
		return NULL;
	}

	o_size_t alignedsize = align_up(size, ALIGNMENT);
	if(!page_head && alignedsize < MAX_BINSIZE){
		if(!__alloc_block(align_up(alignedsize+sizeof(BLOCK_METAINFO)+sizeof(PAGE_METAINFO), PAGESIZE))) return NULL;
	}
	int indx = alignedsize >= 512 ? largebin_index_64(alignedsize) : smallbin_index(alignedsize);
	if(indx != 126){
		if(bins[indx]){
			BLOCK_METAINFO* bmi = bins[indx];
			bins[indx] = bmi->next;
			return (void*)((char*)bmi + sizeof(PAGE_METAINFO));
		}
	}else if(alignedsize < MAX_BINSIZE){
		BLOCK_METAINFO* block = bins[indx];
		BLOCK_METAINFO* best = NULL;
		while(block){
			if(block->size >= alignedsize){
				if(!best || (best && best->size > block->size)){
					best = block;
				}
			}
			block = block->next;
		}
		if(best){
			return (void*)((char*)best + sizeof(PAGE_METAINFO));
		}
	}else{
		o_size_t len = align_up(alignedsize+sizeof(BLOCK_METAINFO), PAGESIZE);
		void* mem = m_mmap(NULL, len, PROT_READ | PROT_WRITE, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);	
		if(mem == MAP_FAILED) return 0;
		BLOCK_METAINFO* bmi = mem;
		bmi->size = len;
		bmi->freed = false;
		return mem + sizeof(BLOCK_METAINFO);
	}

	PAGE_METAINFO* page = page_head;
	while(page){
		if((page->size - page->pos) > alignedsize + sizeof(BLOCK_METAINFO)){
			break;
		}
		page = page->next;
	};

	if(!page){
		if(!__alloc_block(align_up(alignedsize+sizeof(BLOCK_METAINFO)+sizeof(PAGE_METAINFO), PAGESIZE))) return NULL;
		page = page_head;
	};

	void* mem = (char*)page + (sizeof(BLOCK_METAINFO) + page->pos);
	page->pos+=sizeof(BLOCK_METAINFO) + alignedsize;
	BLOCK_METAINFO* bmi = mem;
	bmi->size = alignedsize;
	bmi->freed = false;
	return mem + sizeof(BLOCK_METAINFO);
}

o_bool pile_dealloc(void* ptr){
	BLOCK_METAINFO* bmi = (BLOCK_METAINFO*)((char*)ptr - sizeof(BLOCK_METAINFO));
	if(bmi->freed){
		return false;
	}
	int indx = bmi->size >= 512 ? largebin_index_64(bmi->size) : smallbin_index(bmi->size) ;
	if(bmi->size < MAX_BINSIZE){
		BLOCK_METAINFO* old = bins[indx];
		bmi->freed = true;
		bmi->next = old;
		bins[indx] = bmi;
	}else{
		m_munmap(bmi, bmi->size);
	}
	return true;
}

