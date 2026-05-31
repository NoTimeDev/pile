from typing import cast
from past import * 
from typechecker import Scope, type_to_str
from sys import exit


class CodeGen:
    def __init__(self, ast: Program, scope: Scope) -> None:
        self.ast = ast
        self.gscope = scope 
        self.scope = self.gscope 
        self.lpend = "" 
        
        self.header: list[str] = [
            "bits 64",
            "default rel"
        ]


        self.res_size: int = 0
        self.text_sec: list[str] = ["section .text"]
        self.bss_sec: list[str] = ["section .bss"]
        self.rodata_sec: list[str] = ["section .rodata"]
        self.returnn: bool = True 

        self.strings: dict[str, str] = {}
        self.stringcount: int = 0

        self.IfCount: int = 0
        self.WhileCount: int = 0
        self.reg_size = {
            "rax" : {
                8 : "rax",
                4 : "eax",
                2 : "ax",
                1 : "al",
            },
            "rdx" : {
                8 : "rdx",
                4 : "edx",
                2 : "dx",
                1 : "dl",
            },
            "rcx" : {
                8 : "rcx",
                4 : "ecx",
                2 : "cx",
                1 : "cl",
            }
        }

    def gen(self):
        self.gen_code()
        code = '\n'.join(self.header)
        if len(self.bss_sec) != 1:
            code+='\n'+'\n'.join(self.bss_sec)

        if len(self.text_sec) != 1:
            code+='\n'+'\n'.join(self.text_sec)

        if len(self.rodata_sec) != 1:
            code+='\n'+'\n'.join(self.rodata_sec)

        return code 
    def gen_code(self):
        for var in self.ast.Vars:
            self.gen_var(var)

        for func in self.ast.Functions:
            self.gen_func(func)

        for extern in self.ast.Externs:
            self.header.append(f"extern {extern.Name}")

        for include in self.ast.Includes:
            old = self.ast
            self.ast = include
            self.gen_code()
            self.ast = old

    def getsize(self, node: Type):
        match node.Kind:
            case "Primative":
                prim = cast(Primative, node)
                if prim.Name in ["u64", "u32", "u16", "u8"]:
                    return int(prim.Name[1:]) // 8
                else:
                    return 0
            case "FuncPointer":
                return 8 
            case "Pointer":
                return 8 
            case "Array":
                tp = cast(Array, node)
                return self.getsize(tp.Of) * tp.Size
            case "ArrayPointer":
                return 8
            case "UserDef":
                return cast(int, cast(dict, self.gscope.GetStruct(cast(UserDef, node).Name))['Size'])
            case _:
                print(f"Size of ts is not known: {node.Kind}")
                return 0

    def scopy(self, src: str, dest: str, size: int):
        #8, 4, 2, 1 
        Nums = [8, 4, 2, 1]
        Each = [0, 0, 0, 0]
        pos = 0
        fullsize = 0 
        while pos < len(Nums):
            Each[pos] = size // Nums[pos]
            size-=Nums[pos] * Each[pos] 
            pos+=1

        for indx, times in enumerate(Each):
            for _ in range(0, times):
                num = Nums[indx]
                self.text_sec.append(f"\tmov {self.reg_size['rcx'][num]}, [{src}+{fullsize}]")
                self.text_sec.append(f"\tmov [{dest}+{fullsize}], {self.reg_size['rcx'][num]}")
                fullsize+=num

    def gen_expr(self, node: Expr):
        match node.Kind:
            case "Int":
                node = cast(Int, node)
                self.text_sec.append(f"\t;int: {node.Line}:[{node.Start}:{node.End}]")
                if int(node.Value) > 4_294_967_295:
                    self.text_sec.append(f"\tmovabs rax, {node.Value}")
                    self.text_sec.append(f"\tpush rax")
                else:
                    self.text_sec.append(f"\tpush {node.Value}")
            case "Char":
                node = cast(Char, node)
                self.text_sec.append(f"\t;char: {node.Line}:[{node.Start}:{node.End}]")
                self.text_sec.append(f"\tpush {ord(node.Value)}")
            case "SizeOf":
                node = cast(SizeOf, node)
                self.text_sec.append(f"\t;sizeof: {node.Line}:[{node.Start}:{node.End}]")
                self.text_sec.append(f"\tpush {node.size}")
            case "Operator":
                self.gen_op(cast(Operator, node))
            case "Identifier":
                self.gen_id(cast(Identifer, node))
            case "Bang":
                self.gen_bang(cast(Bang, node))
            case "AddressOf":
                self.gen_address_of(cast(AddressOf, node))
            case "Deref":
                self.gen_deref(cast(Deref, node))
            case "String":
                self.gen_string(cast(String, node))
            case "If":
                self.gen_if(cast(If, node))
            case "StackOp":
                self.gen_stackop(cast(StackOp, node))
            case "Index":
                self.gen_index(cast(Index, node))
            case "As":
                #do nothing LMAO
                pass
            case "Dot":
                self.gen_dot(cast(Dot, node))
            case "Macro":
                self.gen_macro(cast(Macro, node))
            case "BitOperator":
                self.gen_bit(cast(BitOperator, node))
            case "Let":
                self.gen_let(cast(Let, node))
            case _:
                print(f"UnHandled Node(CodeGen): {node.Kind}")
                exit(1)

    def gen_stmt(self, node: Stmt):
        match node.Kind:
            case "StmtExpr":
                self.gen_expr(cast(StmtExpr, node).Expr_) 
            case "Ret":
                self.text_sec.append(f"\t;ret: {node.Line}:[{node.Start}:{node.End}]")
                if self.returnn:
                    self.text_sec.append("\tpop rax")
                self.text_sec.append("\tjmp .RETLAB")
            case "Var":
                self.gen_var(cast(Var, node))
            case "Assing":
                self.gen_assing(cast(Assing, node))
            case "PtrAssing":
                self.gen_ptrassing(cast(PtrAssing, node))
            case "While":
                self.gen_while(cast(While, node))

            case "Break":
                self.text_sec.append(f"\t;break: {node.Line}:[{node.Start}:{node.End}]")
                self.text_sec.append(f"\tjmp {self.lpend}")
            case "Macro":
                self.gen_macro(cast(Macro, node))
            case _:
                print(f"UnHandled Node(CodeGen): {node.Kind}")
                exit(1)

    def gen_bit(self, node: BitOperator):
        self.text_sec.append(f"\t;bit: {node.Line}:[{node.Start}:{node.End}]")
        match node.Value:
            case "and":
                self.text_sec.append("\tpop rbx")
                self.text_sec.append("\tpop rax")
                self.text_sec.append("\tand rax, rbx")
                self.text_sec.append("\tpush rax")
            case "or":
                self.text_sec.append("\tpop rbx")
                self.text_sec.append("\tpop rax")
                self.text_sec.append("\tor rax, rbx")
                self.text_sec.append("\tpush rax")
            case "xor":
                self.text_sec.append("\tpop rbx")
                self.text_sec.append("\tpop rax")
                self.text_sec.append("\txor rax, rbx")
                self.text_sec.append("\tpush rax")
            case "not":
                self.text_sec.append("\tpop rax")
                self.text_sec.append("\tnot rax")
                self.text_sec.append("\tpush rax")
            case "shl":
                self.text_sec.append("\tpop rcx")
                self.text_sec.append("\tpop rax")
                self.text_sec.append("\tshl rax, cl")
                self.text_sec.append("\tpush rax")
            case "shr":
                self.text_sec.append("\tpop rcx")
                self.text_sec.append("\tpop rax")
                self.text_sec.append("\tshr rax, cl")
                self.text_sec.append("\tpush rax")



    def gen_macro(self, node: Macro):
        for i in node.Body:
            self.gen_stmt(i)

    def gen_dot(self, node: Dot):
        self.text_sec.append(f"\t;dot: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f"\tpop rdx")
        if node.Addr:
            self.text_sec.append(f"\tlea rax, [rdx+{node.Offset}]")
            self.text_sec.append(f"\tpush rax")
        else: 
            self.text_sec.append("xor rax, rax")
            self.text_sec.append(f"\tmov {self.reg_size['rax'][node.Size]}, [rdx+{node.Offset}]")
            self.text_sec.append(f"\tpush rax")

    def gen_index(self, node: Index):
        self.text_sec.append(f"\t;index: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f"\tpop rax")
        self.text_sec.append(f"\tpop rbx")
        if node.Addr:
            self.text_sec.append(f"\timul rax, {node.Size}")
            self.text_sec.append(f"\tlea rcx, [rbx+rax]")
        else:
            self.text_sec.append(f"\timul rax, {node.Size}")
            self.text_sec.append(f"\txor rcx, rcx")
            self.text_sec.append(f"\tmov {self.reg_size['rcx'][node.Size]}, [rbx+rax]")
        self.text_sec.append("\tpush rcx")
    def gen_let(self, node: Let):
        self.text_sec.append(f"\t;let: {node.Line}:[{node.Start}:{node.End}]")
        old = self.scope
        self.scope = cast(Scope, node.LScope)

        for i in node.Names:
            var = cast(dict[str, Type | object], self.scope.GetVar(i))
            size = self.getsize(cast(Type, var['Type']))
            self.res_size+=size
            var['Pos'] = f"rbp-{self.res_size}"
            self.text_sec.append(f"\tpop rax")
            self.text_sec.append(f"\t;{i}")
            self.text_sec.append(f"\tmov [rbp-{self.res_size}], {self.reg_size['rax'][cast(int, node.Names[i]['Size'])]}")
        for i in node.Body:
            self.gen_stmt(i)

        self.scope = old
    def gen_stackop(self, node: StackOp):
        self.text_sec.append(f"\t;stackop: {node.Line}:[{node.Start}:{node.End}]")
        match node.Value:
            case "dup":
                self.text_sec.append(f"\tpop rax")
                self.text_sec.append(f"\tpush rax")
                self.text_sec.append(f"\tpush rax")
            case "drop":
                self.text_sec.append(f"\tpop rax")
            case "swap":
                self.text_sec.append(f"\tpop rax")
                self.text_sec.append(f"\tpop rdx")
                self.text_sec.append(f"\tpush rax")
                self.text_sec.append(f"\tpush rdx")

    def gen_while(self, node: While):
        old = self.scope
        oldl = self.lpend
        self.scope = cast(Scope, node.LScope)
        self.text_sec.append(f"\t;while: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f".WCOND{self.WhileCount}:")
        count = self.WhileCount
        self.WhileCount+=1

        wend = self.WhileCount
        self.WhileCount+=1
        for i in node.Cond:
            self.gen_expr(i)

        self.lpend = f".WEND{wend}"
        self.text_sec.append(f"\tpop rax")
        self.text_sec.append(f"\tcmp rax, 0")
        self.text_sec.append(f"\tje .WEND{wend}")
    
        for i in node.Body:
            self.gen_stmt(i)

        self.text_sec.append(f"\tjmp .WCOND{count}")
        self.text_sec.append(f".WEND{wend}:")

        self.scope = old
        self.lpend = oldl
    
    def gen_if(self, node: If):
        old = self.scope
        self.scope = cast(Scope, node.LScope)

        self.text_sec.append(f"\t;if: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f".IF{self.IfCount}:")
        count = self.IfCount
        self.IfCount+=1 
        for i in node.Cond:
            self.gen_expr(i)
        self.text_sec.append(f"\tpop rax")
        self.text_sec.append(f"\tcmp rax, 0")
        self.text_sec.append(f"\t")
        nextpos = len(self.text_sec)

        for i in node.Consequence:
            self.gen_stmt(i)


        self.text_sec.append(f"\t")
        endpos = len(self.text_sec)

        end = ""
        next = ""
        if node.Alternate != None:
            if node.Alternate.Kind == "If":
                next, end = self.gen_if(cast(If, node.Alternate))
            else:
                next, end = self.gen_else(cast(Else, node.Alternate))
        else:
            self.text_sec.append(f".END{self.IfCount}:")
            endcount = self.IfCount
            self.IfCount+=1 
            end = f'.END{endcount}'
        if node.Alternate != None:
            self.text_sec[endpos-1] = f"\tjmp {end}"
        if next != "":
            self.text_sec[nextpos-1] = f"\tje {next}"
        else:
            self.text_sec[nextpos-1] = f"\tje {end}"


        self.scope = old
        return (f".IF{count}", end)

    def gen_else(self, node: Else):
        old = self.scope
        self.scope = cast(Scope, node.LScope)
        self.text_sec.append(f"\t;else: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f".ELSE{self.IfCount}:")
        count = self.IfCount
        self.IfCount+=1 

        for i in node.Consequence:
            self.gen_stmt(i)
    
        self.text_sec.append(f".END{self.IfCount}:")
        endcount = self.IfCount
        self.IfCount+=1 
        end = f'.END{endcount}'
        self.scope = old
        return (f".ELSE{count}", end) 

    def gen_string(self, node: String):
        if self.strings.get(node.Value) == None:
            self.rodata_sec.append(f"\tSN{self.stringcount}:\n\t\tdq {len(node.Value)}\n\t\tdb `{node.Value.encode("unicode_escape").decode("ascii")}`")
            self.strings.update({node.Value : f"SN{self.stringcount}"})
            self.stringcount+=1 
        self.text_sec.append(f"\t;string: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f"\tlea rax, [{self.strings[node.Value]}+8]")
        self.text_sec.append(f"\tpush rax")

    def gen_deref(self, node: Deref):
        self.text_sec.append("\tpop rdx")
        self.text_sec.append("\txor rax, rax")
        self.text_sec.append(f"\tmov {self.reg_size['rax'][node.Size]}, [rdx]")
        self.text_sec.append("\tpush rax")

    def gen_ptrassing(self, node: PtrAssing):
        self.text_sec.append(f"\t;ptrassing: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f"\tpop rax")
        self.text_sec.append(f"\tpop rdx")
        self.text_sec.append(f"\tmov [rax], {self.reg_size['rdx'][node.Size]}")

    def gen_address_of(self, node: AddressOf):
        var = cast(dict[str, Type | object], self.scope.GetVar(node.Name))
        self.text_sec.append(f"\t;addressof:{node.Name}: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f"\tlea rax, [{var['Pos']}]")
        self.text_sec.append(f"\tpush rax")

    def gen_assing(self, node: Assing):
        var = cast(dict[str, Type | object], self.scope.GetVar(node.Name))
        self.text_sec.append(f"\t;varassing:{node.Name}: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append(f"\tpop rax")
        self.text_sec.append(f"\tmov [{var['Pos']}], {self.reg_size['rax'][node.Size]}")

    def gen_var(self, node: Var):
        getsize = self.getsize(node.Type_)
        if self.scope == self.gscope:
            var = cast(dict[str, Type | object], self.gscope.GetVar(node.Name))
            self.bss_sec.append(f"\t;varinit:{node.Name}: {node.Line}:[{node.Start}:{node.End}]")
            self.bss_sec.append(f"\t{node.Name} resb {getsize}")
            var['Pos'] = node.Name
        else:
            self.text_sec.append(f"\t;varinit:{node.Name}: {node.Line}:[{node.Start}:{node.End}]")
            self.res_size+=getsize
            var = cast(dict[str, Type | object], self.scope.GetVar(node.Name))
            var['Pos'] = f"rbp-{self.res_size}"

    def gen_bang(self, node: Bang):
        self.text_sec.append(f"\t;call: {node.Line}:[{node.Start}:{node.End}]")
        self.text_sec.append("\tpop rax")
        self.text_sec.append("\tcall rax")
        if node.ShouldPush:
            self.text_sec.append("\tpush rax")

    def gen_id(self, node: Identifer):
        self.text_sec.append(f"\t;load id:{node.Name}: {node.Line}:[{node.Start}:{node.End}]")
        var = cast(dict[str, Type | object], self.scope.GetVar(node.Name))
        vartp =cast(Type, var['Type'])
        if var.get('Func') != None or var.get('Extern') != None:
            self.text_sec.append(f"\tpush {node.Name}")
        else:
            if vartp.Kind in ["UserDef", "Array"]:
                size = self.getsize(vartp)
                self.res_size+=size 
                self.text_sec.append(f"\tlea rax, [{var['Pos']}]")
                self.text_sec.append(f"\tlea rdx, [rbp-{self.res_size}]")
                self.scopy("rax", "rdx", size)
                self.text_sec.append(f"\tpush rdx")
            else:
                size = self.getsize(vartp)
                self.text_sec.append(f"\txor rax, rax")
                self.text_sec.append(f"\tmov {self.reg_size['rax'][size]}, [{var['Pos']}]") 
                self.text_sec.append(f"\tpush rax")

    def gen_op(self, node: Operator):
        self.text_sec.append(f"\t;op: {node.Line}:[{node.Start}:{node.End}]")
        match node.Value:
            case "+":
                self.text_sec.append("\tpop rax") 
                self.text_sec.append("\tpop rdx")
                self.text_sec.append("\tadd rax, rdx")
                self.text_sec.append("\tpush rax")
            case '-':
                self.text_sec.append("\tpop rdx")
                self.text_sec.append("\tpop rax") 
                self.text_sec.append("\tsub rax, rdx")
                self.text_sec.append("\tpush rax")
            case '*':
                self.text_sec.append("\tpop rdx")
                self.text_sec.append("\tpop rax") 
                self.text_sec.append("\timul rax, rdx")
                self.text_sec.append("\tpush rax")
            case '/':
                self.text_sec.append("\txor rdx, rdx")
                self.text_sec.append("\tpop rcx")
                self.text_sec.append("\tpop rax") 
                self.text_sec.append("\tdiv rcx")
                self.text_sec.append("\tpush rax")
            case "%":
                self.text_sec.append("\txor rdx, rdx")
                self.text_sec.append("\tpop rcx")
                self.text_sec.append("\tpop rax") 
                self.text_sec.append("\tdiv rcx")
                self.text_sec.append("\tpush rdx")
            case "<" | ">" | "<=" | ">=" | "==" | "!=":
                Instr = {
                    "<" : "setb",
                    ">" : "rsetb",
                    "<=" : "rsetnb",
                    ">=" : "setnb",
                    "==" : "sete",
                    "!=" : "setne",
                }

                self.text_sec.append("\tpop rax") 
                self.text_sec.append("\tpop rdx")
                inst = Instr[node.Value]
                if inst[0] == 'r':
                    inst = inst[1:]
                    self.text_sec.append("\tcmp rax, rdx")
                else:
                    self.text_sec.append("\tcmp rdx, rax")
                self.text_sec.append(f"\t{inst} al")
                self.text_sec.append(f"\tmovzx eax, al")
                self.text_sec.append(f"\tpush rax")
            case  _:
                print(f"UnHandled Operator(CodeGen): {node.Value}")
                exit(1)

    def gen_func(self, node: Function):
        self.res_size = 0
        self.IfCount = 0
        self.WhileCount = 0
        self.returnn = False if type_to_str(node.RetType) == "void" else True 
        self.scope = cast(Scope, cast(dict, self.gscope.GetVar(node.Name))['Scope'])

        self.text_sec.append(f";func: {node.Line}:[{node.Start}:{node.End}]")
        self.header.append(f"global {node.Name}")
        

        self.text_sec.append(f"{node.Name}:")
        self.text_sec.append("\tpush rbp")
        self.text_sec.append("\tmov rbp, rsp")
        self.text_sec.append("\tsub rsp, 0")
        pos = len(self.text_sec)

       
        start = 8 + (len(node.Paramaters) * 8) 
        for i in node.Paramaters:
            var = cast(dict[str, Type | object], self.scope.GetVar(i.Name))
            var['Pos'] = f"rbp+{start}"
            start-=8 

        for i in node.Body:
            self.gen_stmt(i)

        def aling(num: int, by: int) -> int:
            return (((num + by) - 1) // by) * by 

        self.text_sec.append(".RETLAB:")

        self.scope = self.gscope

        self.text_sec.append("\tmov rsp, rbp")
        self.text_sec.append("\tpop rbp")
        self.text_sec.append(f"\tret {len(node.Paramaters * 8)}")
        self.text_sec[pos-1] = f"\tsub rsp, {aling(self.res_size, 16)}"
 
