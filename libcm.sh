nasm ./lib/libpile.s -o ./lib/libpile.o -felf64
nasm ./lib/startup.s -o ./lib/startup.o -felf64
gcc -nostdlib -nostartfiles -fno-stack-protector -o alloc.o ./c_libs/alloc.c -c 
ar rcs alloc.a alloc.o
mv alloc.a ./lib/alloc.a
rm -r alloc.o
gcc -nostdlib -nostartfiles -fno-stack-protector -o common.o ./c_libs/common.c -c 
ar rcs common.a common.o
mv common.a ./lib/common.a
rm -r common.o
