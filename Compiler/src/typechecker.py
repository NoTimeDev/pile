from typing import cast, overload
from typing_extensions import type_repr
from past import *
from sys import exit

class Scope:
    def __init__(self, Parent: Optional[Scope] = None) -> None:
        self.Parent: Optional[Scope] = Parent
        #a function is also a variable it just has the type of a function pointer
        self.Vars: dict[str, dict[str, Type | object]] = {} 
        self.Structs: dict[str, dict] = {} 

    def AddVar(self, Name: str, Info: dict[str, object | Type]) -> bool:
        if self.Vars.get(Name) != None: 
            return False 
        self.Vars[Name] = Info 
        return True 

    def GetVar(self, Name: str) -> Optional[dict[str, object | Type]]:
        if self.Vars.get(Name) != None:
            return self.Vars[Name]
        if self.Parent != None:
            return self.Parent.GetVar(Name)
        return None

    def AddStruct(self, Name: str, Info: dict[str, Any | Struct]) -> bool:
        if self.Structs.get(Name) != None: 
            return False 
        self.Structs[Name] = Info 
        return True 

    def GetStruct(self, Name: str) -> Optional[dict[str, Any | Struct]]:
        if self.Structs.get(Name) != None:
            return self.Structs[Name]
        if self.Parent != None:
            return self.Parent.GetStruct(Name)
        return None
def type_to_str(node: Type) -> str:
    match node.Kind:
        case 'Primative':
            return cast(Primative, node).Name
        case "FuncPointer":
            node = cast(FuncPointer, node)
            fnstr: str = "func("
            length = len(node.Paramaters)
            for indx, tp in enumerate(node.Paramaters):
                fnstr+=type_to_str(tp)
                if indx + 1 != length:
                    fnstr+=","
            fnstr+=f") -> {type_to_str(node.RetType)}"
            return fnstr
        case "Pointer":
            return "*"+type_to_str(cast(Pointer, node).To)
        case "Array":
            n = cast(Array, node)
            return f"[{n.Size}]{type_to_str(n.Of)}"
        case "ArrayPointer":
            n = cast(ArrayPointer, node)
            return f"[]{type_to_str(n.Of)}"
        case "UserDef":
            return cast(UserDef, node).Name
        case _:
            print(f"Unhanled Node(Typechecker): {node.Kind}")
            exit(1)

class TypeChecker:
    def __init__(self, ast:  Program):
        self.ast: Program = ast
        self.Stack: list[str] = []
        self.GScope: Scope = Scope()
        self.CScope: Scope = self.GScope
        self.return_type: str = "" 
        self.InLoop: bool = False
        self.AlDefer: bool = True 
    

    def Report(self, node: Stmt | Expr | Type, msg: str):
        print(f"Pile:{self.ast.FileName}:{node.Line}:[{node.Start}:{node.End}]: {msg}")
        exit(1)

    def check(self):
        self.pass1()
        self.pass2()
        self.pass3()

    def align(self, num: int, by: int) -> int:
        return (((num + by) - 1) // by) * by 
    def pass1(self):
        for i in self.ast.Structs:
            self.GScope.AddStruct(i.Name,{
                "Node" : i
            })

        for i in self.ast.Functions:
            FPtr = FuncPointer(0, 0, 0, [], i.RetType)
            for ptype in i.Paramaters:
                FPtr.Paramaters.append(ptype.Type_)
            if self.GScope.AddVar(i.Name, {
                "Type" : FPtr,
                "Func" : True
            }) == False:
                self.Report(i, f"Function '{i.Name}' already exist")
        for i in self.ast.Vars:
            self.handle_var(i)
        
        for i in self.ast.Externs:
            FPtr = FuncPointer(0, 0, 0, i.Paramaters, i.RetType)
            existcheck = self.GScope.GetVar(i.Name)
            if existcheck != None:
                if existcheck.get("Extern") == None:
                    self.Report(i, f"Function '{i.Name}' already exist")
                else:
                    CFptr = cast(FuncPointer, existcheck['Type'])
                    if type_to_str(CFptr) != type_to_str(FPtr):
                        self.Report(i, f"Extern '{i.Name}' was defined as '{type_to_str(CFptr)}' but got '{type_to_str(FPtr)}'")


            self.GScope.AddVar(i.Name, {
                "Type" : FPtr,
                "Extern" : True
            })

        for i in self.ast.Includes:
            old = self.ast
            self.ast = i
            self.pass1() 
            self.ast = old

    def pass2(self):
        for struct in self.ast.Structs:
            def CheckStruct(stc: Struct, using: list[str]):
                for _, value in stc.Fields.items():
                    Tp = cast(Type, value['Type'])
                    if Tp.Kind == "UserDef":
                        fname = cast(UserDef, Tp).Name
                        if fname in using:
                            self.Report(stc, f"{fname} used circularly")
                        other = self.GScope.GetStruct(fname)
                        if other == None:
                            self.Report(stc, f"{fname} does not exist")
                        CheckStruct(cast(Struct, other['Node']), using + [fname])
                    elif Tp.Kind == "Array":
                        def GetEnd(typ: Type):
                            if typ.Kind == "Array":
                                return GetEnd(cast(Array, typ).Of)
                            else:
                                return typ 
                        Tp = GetEnd(Tp)
                        if Tp.Kind == "UserDef":
                            fname = cast(UserDef, Tp).Name
                            if fname in using:
                                self.Report(stc, f"{fname} used circularly")
                            other = self.GScope.GetStruct(fname)
                            if other == None:
                                self.Report(stc, f"{fname} does not exist")
                            CheckStruct(cast(Struct, other['Node']), using + [fname])
                    
            CheckStruct(struct, [struct.Name])
        
        for struct in self.ast.Structs:
            def getalign(node: Type):
                if node.Kind == "UserDef":
                    node = cast(UserDef, node)
                    sdi = cast(dict ,self.GScope.GetStruct(node.Name)) 
                    return cast(int, sdi['Alignment'])
                elif node.Kind == "Array":
                    node = cast(Array, node)
                    return getalign(node.Of)
                else:
                    return getsize(node) 

            def getsize(node: Type) -> int:
                if node.Kind == "Primative":
                    return self.getsize(type_to_str(node))
                elif node.Kind == "Pointer":
                    return 8 
                elif node.Kind == "FuncPointer":
                    return 8 
                elif node.Kind == "ArrayPointer":
                    return 8 
                elif node.Kind == "Array":
                    node = cast(Array, node)
                    return node.Size * getsize(node.Of)
                elif node.Kind == "UserDef":
                    node = cast(UserDef, node)
                    sdi = cast(dict ,self.GScope.GetStruct(node.Name)) 
                    if sdi.get("Size") != None:
                        return sdi['Size'] 
                    else:
                        Size: int = 0
                        Offsets: dict[str, int] = {}
                        alignment: int = 0
                        stc = cast(Struct, sdi['Node'])
                        for name, value in stc.Fields.items():
                            ESize = getsize(cast(Type, value['Type']))
                            VAlign = getalign(cast(Type, value['Type']))
                            Size = self.align(Size, VAlign)
                            Offsets[name] = Size
                            Size+=ESize
                            alignment = max(alignment, VAlign)
                        Size = self.align(Size, alignment)
                        sdi['Size'] = Size
                        sdi['Offsets'] = Offsets
                        sdi['Alignment'] = alignment
                        return Size
                else:
                    return 0 
            getsize(UserDef(0,0,0,Name=struct.Name))    
        
        for i in self.ast.Includes:
            old = self.ast
            self.ast = i
            self.pass2() 
            self.ast = old


    def pass3(self):
        for func in self.ast.Functions:
            self.Stack = []

            self.CScope = Scope(self.GScope) 
            cast(dict, self.GScope.GetVar(func.Name))['Scope'] = self.CScope
            self.return_type = type_to_str(func.RetType)
            
            for i in func.Paramaters:
                if self.CScope.AddVar(i.Name, {
                    "Type" : i.Type_
                }) == False:
                    self.Report(i, f"Paramater '{i.Name}' already exist")

            for node in func.Body:
                self.handle_stmt(node)
           
            self.CScope = self.GScope
        
        
        for i in self.ast.Includes:
            old = self.ast
            self.ast = i
            self.pass3() 
            self.ast = old

    def decay(self, tp: Type) -> Type:
        if tp.Kind == "Array":
            return ArrayPointer(
                0, 0, 0,
                Of=cast(Array, tp).Of
            )
        if tp.Kind == "UserDef":
            return Pointer(
                0, 0, 0,
                To=tp
            )
        else:
            return tp 

    def str_to_type(self, a) -> Type:
        if a[0] == '*':
            return Pointer(
                0, 0, 0, 
                To=self.str_to_type(a[1:])
            )
        elif a[:5] == "func(":
            fptr = a
            OArgs = fptr[5:fptr.rfind(")")].split(",")
            OArgs = OArgs if OArgs != [''] else []
            Args = [] 
            pos = 0
            while pos < len(OArgs):
                if OArgs[pos][:5] == "func(":
                    f_func: str = ""
                    while OArgs[pos].find("->") == -1:
                        f_func+=OArgs[pos]+","
                        pos+=1
                    f_func.rstrip(",")
                    f_func+=OArgs[pos]
                    pos+=1 
                    Args.append(f_func)
                else:
                    Args.append(OArgs[pos])
                    pos+=1 

            RetType = a[a.rfind('->')+3:]
            RArgs = []
            for i in Args:
                RArgs.append(self.str_to_type(i))
            return FuncPointer(
                0, 0, 0,
                Paramaters=RArgs,
                RetType=self.str_to_type(RetType)
            )
        elif a[0] == '[':
            if a[1].isdigit():
                size = int(a[1:a.index(']')])
                return Array(
                    0, 0, 0,
                    Size=size,
                    Of=self.str_to_type(a[a.index(']')+1:])
                )
            else:
                return ArrayPointer(
                    0, 0, 0,
                    Of=self.str_to_type(a[2:])
                )
        elif a in ["u64", "u32", "u16", "u8", "void"]:
            return Primative(
                0, 0, 0,
                Name=a
            )
        else:
            return UserDef(
                0, 0, 0, Name=a
            )

    def getsize(self, a) -> int:
        if a[0] == '*' or a[:5] == "func(":
            return 8 
        elif a in ["u64", "u32", "u16", "u8"]:
            return int(a[1:]) // 8
        elif a[0] == '[':
            if a[1].isdigit():
                return int(a[1:a.index(']')]) * self.getsize(a[a.index(']')+1:])
            else:
                return 8
        else:
            sdi = self.GScope.GetStruct(a)
            if sdi != None:
                return sdi['Size']  #type: ignore 
        return 0

    def handle_stmt(self, node: Stmt):
        match node.Kind:
            case 'StmtExpr':
                self.handle_expr(cast(StmtExpr, node).Expr_)
            case "Ret":
                self.handle_ret(cast(RetStmt, node))
            case "Var":
                self.handle_var(cast(Var, node))
            case "Assing":
                self.handle_asing(cast(Assing, node))
            case "PtrAssing":
                self.handle_ptrassing(cast(PtrAssing, node))
            case "While":
                self.handle_while(cast(While, node))

            case "Break":
                if self.InLoop == False:
                    self.Report(node, "break must be in a loop")
            case "Macro":
                self.handle_macro(cast(Macro, node))
            case _:
                print(f"Unhanled Node(Typechecker): {node.Kind}")
                exit(1)
    
    def handle_macro(self, node: Macro):
        for i in node.Body:
            self.handle_stmt(i)

    def can_cast(self, a, b) -> bool:
        #typeof(b) can cast to become typeof(a)
        Ints = ["u64", "u32", "u16", "u8"]
        if a == b:
            return True
        elif (a in Ints) and (b in Ints):
            return True
        elif a[0] == '*' and b[0] == '*':
            if a[1:] == "void":
                return True 
            return False
        elif b[0] == '[' and a[0] == '*':
            if a[1:] == "void":
                return True 
            return False 
        elif b[0] == '*' and a[0] == '[':
            if b[1:] == "void":
                return True 
            return False
        return False
     
    def handle_let(self, node: Let):
        if len(self.Stack) < len(node.Names.keys()):
            self.Report(node, f"Not enough args for let")
        oldscp = self.CScope

        self.CScope = Scope(oldscp)
        for i in node.Names:
            tp = self.Stack.pop()
            node.Names[i].update({
                "Size" : self.getsize(tp)
            })
            self.CScope.AddVar(i, {
                "Type" : self.str_to_type(tp) 
            })

        for i in node.Body:
            self.handle_stmt(i)

        node.LScope = self.CScope
        self.CScope = oldscp
    def handle_while(self, node: While):
        Old = self.Stack
        self.Stack = []

        inw = self.InLoop
        self.InLoop = True 

        oldscp = self.CScope
        self.CScope = Scope(oldscp)
        node.LScope = self.CScope
 
        self.AlDefer = False 
        for i in node.Cond:
            self.handle_expr(i)
        self.AlDefer = True 

        if len(self.Stack) != 1:
            self.Report(node, f"Condition should end with 1 value on the stack found {len(self.Stack)}")
        tp = self.Stack.pop()
        if not tp in ["u64", "u32", "u16", "u8"]:
            self.Report(node, f"Expected the value on stack to be a int type but got '{tp}'")
        for i in node.Body:
            self.handle_stmt(i)
        
        if len(self.Stack) != 0:
            self.Report(node, f"Body of while should leave no elements on the stack found {len(self.Stack)}")

        self.InLoop = inw
        self.CScope = oldscp
        Cur = self.Stack
        self.Stack = Old 
        return Cur
    def handle_if(self, node: If, Og: bool = True):
        Old = self.Stack
        self.Stack = []

        oldscp = self.CScope
        self.CScope = Scope(oldscp)
        node.LScope = self.CScope
       
        self.AlDefer = False 
        for i in node.Cond:
            self.handle_expr(i)
        self.AlDefer = True

        if len(self.Stack) != 1:
            self.Report(node, f"Condition should end with 1 value on the stack")
        tp = self.Stack.pop()
        if not tp in ["u64", "u32", "u16", "u8"]:
            self.Report(node, f"Expected the value on stack to be a int type but got '{tp}'")
        for i in node.Consequence:
            self.handle_stmt(i)
        
        if node.Alternate != None:
            self.CScope = oldscp
            if node.Alternate.Kind == "If":
                AStack = self.handle_if(cast(If, node.Alternate), False)
            else:
                AStack = self.handle_else(cast(Else, node.Alternate))
            if AStack != self.Stack:
                self.Report(node, f"If statement all consequence must have the same values on the stack but got '{self.Stack}' & '{AStack}'")
            self.CScope = node.LScope

        self.CScope = oldscp

        Cur = self.Stack
        self.Stack = Old 
        if Og: 
            self.Stack+=Cur
        return Cur 

    def handle_else(self, node: Else):
        Old = self.Stack
        self.Stack = []
        
        oldscp = self.CScope
        self.CScope = Scope(oldscp)
        node.LScope = self.CScope
        
        for i in node.Consequence:
            self.handle_stmt(i)

        self.CScope = oldscp
        Cur = self.Stack
        self.Stack = Old 
        return Cur
    def handle_as(self, node: As):
        if len(self.Stack) == 0:
            self.Report(node, f"Not enough args for as")
        tp = self.Stack.pop()
        astp = type_to_str(node.AsType)
        self.Stack.append(astp)

    def handle_ptrassing(self, node: PtrAssing):
        if len(self.Stack) < 2:
            self.Report(node, f"Not enough args for ptrassing")

        tp = self.Stack.pop()
        data = self.Stack.pop()
        if tp[0] != '*':
            self.Report(node, f"Exepcted a pointer but recived '{tp}'")
        rest = tp[1:]
        if rest != data:
            self.Report(node, f"expected {rest} but recived {data}")

        node.Size = self.getsize(tp[1:])


    def handle_var(self, node: Var):
        self.CScope.AddVar(node.Name, {
            "Type" : node.Type_
        })

    def handle_asing(self, node: Assing):
        if len(self.Stack) == 0:
            self.Report(node, f"Not enough args for ptrassing")

        iden = self.CScope.GetVar(node.Name)
        if iden == None:
            self.Report(node, f"Identifier '{node.Name}' does not exist")
        if iden.get("Func") != None:
            self.Report(node, f"'{node.Name}', Cannot assing a function")
    
        identp = type_to_str(self.decay(cast(Type, iden['Type'])))
        tp = self.Stack.pop()
        if identp != tp:
            self.Report(node, f"expected {identp} but recived {tp}")

        node.Size = self.getsize(tp)
      
    def handle_id(self, node: Identifer):
        iden = self.CScope.GetVar(node.Name)
        if iden == None:
            self.Report(node, f"Identifier '{node.Name}' does not exist")
        self.Stack.append(
            type_to_str(self.decay(iden["Type"])) #type: ignore
        )
        
    def handle_ret(self, node: RetStmt):
        if self.return_type != "void":
            if len(self.Stack) == 0:
                self.Report(node, "Not enough args on the stack for return")
            if not self.can_cast(self.return_type, self.Stack[-1]):
                self.Report(node, f"Cannot return {self.Stack[-1]} expected {self.return_type}")
            self.Stack.pop()

    def handle_operator(self, node: Operator):
        if len(self.Stack) < 2:
            if len(self.Stack) == 0:
                self.Report(node, "No args on the stack")
            self.Report(node, "Not enough args on the stack for operation")
        b, a = (self.Stack.pop(), self.Stack.pop())
        
        Ints = ["u64", "u32", "u16", "u8"]
        def ok(a, b):
            if (a in Ints) and (b in Ints):
                return True 
            if ((a in Ints) or (b in Ints)) and ((a[0] == '*') or (b[0] == '*')):
                return True
            if a[0] == '*' and b[0] == '*':
                return True
            return False

        if not ok(a, b):
            self.Report(node, f"Cannot do operation on '{a}', '{b}'")
        
        if node.Value in ["<", ">", ">=", "<=", "==", "!="]:
            self.Stack.append('u8')
        else:
            self.Stack.append(a)
   
    def handle_bang(self, node: Bang):
        if len(self.Stack) == 0:
            self.Report(node, "No args on the stack")
        fptr = self.Stack.pop()
        if fptr[:5] != "func(":
            self.Report(node, f"'!' expects a function pointer but recived '{fptr}'")
        OArgs = fptr[5:fptr.rfind(")")].split(",")
        OArgs = OArgs if OArgs != [''] else []
        Args = [] 
        pos = 0
        while pos < len(OArgs):
            if OArgs[pos][:5] == "func(":
                f_func: str = ""
                while OArgs[pos].find("->") == -1:
                    f_func+=OArgs[pos]+","
                    pos+=1
                f_func.rstrip(",")
                f_func+=OArgs[pos]
                pos+=1 
                Args.append(f_func)
            else:
                Args.append(OArgs[pos])
                pos+=1 

        if len(self.Stack) < len(Args):
            self.Report(node, f"{fptr} expected {len(Args)} args but recived {len(self.Stack)}")

        SArgs = self.Stack[-len(Args):]
        del self.Stack[-len(Args):]
        for indx, tp in enumerate(Args):
            if tp != SArgs[indx]:
                if not self.can_cast(tp, SArgs[indx]):
                    self.Report(node, f"{fptr} arg {indx+1} expected to be '{tp}' but recived '{SArgs[indx]}'")
        RetType = fptr[fptr.index("->")+3:]
        if RetType != "void":
            node.ShouldPush = True
            self.Stack.append(RetType)

    def handle_address_of(self, node: AddressOf):
        iden = self.CScope.GetVar(node.Name)
        if iden == None:
            self.Report(node, f"Identifier '{node.Name}' does not exist")
        if iden.get("Func") != None:
            self.Report(node, f"'{node.Name}', Cannot get the address of a function(just writing the name of the function pushes a func ptr)")
            

        itp =cast(Type, iden['Type'])
        if itp.Kind in ["Array", "UserDef"]:
            identp = type_to_str(self.decay(itp))
        else:
            identp = "*"+type_to_str(self.decay(itp))
        self.Stack.append(identp)
    def handle_deref(self, node: Deref):
        if len(self.Stack) == 0:
            self.Report(node, "No args on the stack")
        
        tp = self.Stack.pop()
        if tp[0] != "*":
            self.Report(node, f"Exepcted a pointer but recived '{tp}'")
        
        node.Size = self.getsize(tp[1:])

        self.Stack.append(tp[1:])

    def handle_stackop(self, node: StackOp):
        match node.Value:
            case "drop":
                if len(self.Stack) == 0:
                    self.Report(node, "No args on the stack")
                self.Stack.pop()
            case "swap":
                if len(self.Stack) < 2:
                    self.Report(node, "Not enough args on the stack")
                a, b = (self.Stack.pop(), self.Stack.pop())
                self.Stack.append(a)
                self.Stack.append(b)
            case "dup":
                if len(self.Stack) == 0:
                    self.Report(node, "No args on the stack")
                a = self.Stack.pop()
                self.Stack.append(a)
                self.Stack.append(a)
    def handle_sizeof(self, node: SizeOf):
        self.Stack.append("u64")
        node.size = self.getsize(type_to_str(node.tp))

    def handle_index(self, node: Index):
        if len(self.Stack) < 2:
            self.Report(node, "Not enough args on the stack")

        pos = self.Stack.pop()
        arr = self.Stack.pop()
        if arr[0] != "[":
            self.Report(node, f"Exepcted a array pointer but recived '{arr}'")
       
        if pos != "u64":
            self.Report(node, f"Exepcted a u64 but recived '{pos}'")

        if node.Addr:
            tp = cast(ArrayPointer, self.str_to_type(arr))
            if tp.Of.Kind == "Array":
                self.Stack.append(type_to_str(self.decay(tp.Of)))
            else:
                self.Stack.append("*"+arr[2:])
        else:
            tp = cast(ArrayPointer, self.str_to_type(arr))
            if tp.Of.Kind == "Array":
                self.Report(node, f"Cannot index a multidimensional array without getting the address")
            if tp.Of.Kind == "UserDef":
                self.Report(node, f"Cannot index a struct without getting the address")
            self.Stack.append(arr[2:])
        node.Size = self.getsize(arr[2:])
 
    def handle_dot(self, node: Dot):
        if len(self.Stack) == 0:
            self.Report(node, "Not enough args on the stack")
        tp = self.Stack.pop()
        if tp[0] != '*':
            self.Report(node, f"Expected a pointer to a struct")
       
        struct = self.GScope.GetStruct(tp[1:])
        if struct == None:
            self.Report(node, f"{tp[1:]} is not a struct")
           
        if cast(dict, struct['Offsets']).get(node.Name) == None:
            self.Report(node, f"{node.Name} is not a field")
      
        ftype: Type = cast(Struct, struct['Node']).Fields[node.Name]['Type']
        if ftype.Kind == "Array" and node.Addr == False:
            self.Report(node, f"{node.Name} is an array, you must get the address")
        if ftype.Kind == "UserDef" and node.Addr == False:
            self.Report(node, f"{node.Name} is an struct, you must get the address")

        node.Offset = cast(dict[str, int], struct['Offsets'])[node.Name]
        node.Size = self.getsize(type_to_str(ftype)) 
        if ftype.Kind in ["Array", "UserDef"]:
            self.Stack.append(type_to_str(self.decay(ftype)))
        else:
            if node.Addr:
                self.Stack.append("*"+type_to_str(ftype))
            else:
                self.Stack.append(type_to_str(ftype))

    def handle_bit(self, node: BitOperator):
        Ints = ["u64", "u32", "u16", "u8"]
        if node.Value == "not":
            if len(self.Stack) == 0:
                self.Report(node, "No args on the stack")
            a = self.Stack.pop()
            if not a in Ints:
                self.Report(node, f"Cannot do operation on '{a}'")
            self.Stack.append(a)
            return

        if len(self.Stack) < 2:
            if len(self.Stack) == 0:
                self.Report(node, "No args on the stack")
            self.Report(node, "Not enough args on the stack for operation")
        b, a = (self.Stack.pop(), self.Stack.pop())

        if (not a in Ints) or (not b in Ints):
            self.Report(node, f"Expected ints")
        
        if a != b:
            self.Report(node, f"Cannot do operation on '{a}', '{b}'")
        self.Stack.append(a)
   

    def handle_expr(self, node: Expr):
        match node.Kind:
            case "Int":
                self.Stack.append("u64")
            case "Identifier":
                self.handle_id(cast(Identifer, node))
            case "Operator":
                self.handle_operator(cast(Operator, node))
            case "Bang":
                self.handle_bang(cast(Bang, node))
            case "AddressOf":
                self.handle_address_of(cast(AddressOf, node))
            case "Deref":
                self.handle_deref(cast(Deref, node))
            case "String":
                self.Stack.append("*u8")
            case "If":
                self.handle_if(cast(If, node))
            case "StackOp":
                self.handle_stackop(cast(StackOp, node))
            case "SizeOf":
                self.handle_sizeof(cast(SizeOf, node))
            case "Char":
                self.Stack.append("u8")
            case "Index":
                self.handle_index(cast(Index, node))
            case "As":
                self.handle_as(cast(As, node))
            case "Dot":
                self.handle_dot(cast(Dot, node))
            case "Macro":
                self.handle_macro(cast(Macro, node))
            case "BitOperator":
                self.handle_bit(cast(BitOperator, node))            
            case "Let":
                self.handle_let(cast(Let, node))
            case _:
                print(f"Unhanled Node(Typechecker): {node.Kind}")
                exit(1)
