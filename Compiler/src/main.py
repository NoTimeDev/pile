from dataclasses import asdict
import os
import sys 
from lexer import * 
from parser import *
from typechecker import *
from codegen import *
import subprocess
from sys import exit

def main(argc: int, argv: list[str]) -> int: 
    if argc == 1:
        print("Pile: No input files")
        return 1 

    stdpath: str = "./std"
    libpath: str = "./lib"
    name = "out"

    run = False 
    runargs = []
    filename = argv[1]
    if "-std" in argv:
        stdpath = argv[argv.index("-std")+1]
   
    if "-lib" in argv:
        libpath = argv[argv.index("-lib")+1]

    if "run" in argv:
        run = True
        runargs = argv[argv.index("run")+1:]
    if "-o" in argv:
        name = argv[argv.index("-o")+1]

    if not os.path.isdir(stdpath):
        print(f"Pile: '{stdpath}' does not exist")
        return 1
    if not os.path.isfile(filename):
        print(f"Pile: '{filename}' does not exist")
        return 1

    code = open(filename, 'r').read()
    Tokens = lex(filename, code)
    #for i in Tokens:
        #print(i)


    pclass = Parser(filename, Tokens, stdpath)
    ast = pclass.parse()
    
    tc = TypeChecker(ast)
    tc.check()
    #print(json.dumps(asdict(ast), indent=4))

    cg = CodeGen(ast, tc.GScope)
    code = cg.gen()

    with open(name+".s", "w") as File:
        File.write(code)

    links = [os.path.join(libpath, f) for f in os.listdir(libpath) if f[-2:] == '.o']
    links_A = [os.path.join(libpath, f) for f in os.listdir(libpath) if f[-2:] == '.a']

    nasm = ["nasm", name+".s", "-o", name+".o", "-felf64"]
    linker = ["ld", name+".o"] + links + links_A + ["-o", name]
    print(f"Running: {nasm}")
    e = subprocess.run(nasm)
    if e.returncode != 0:
        return 1
    print(f"Running: {linker}")
    e = subprocess.run(linker)
    if e.returncode != 0:
        return 1

    if run:
        cmd = ["./" + name] + runargs
        print(f"Running: {cmd}")
        code = subprocess.run(cmd)
        print(f"Exit code:{code.returncode}")
    return 0 
if __name__ == '__main__':
    sys.exit(main(len(sys.argv), sys.argv))
