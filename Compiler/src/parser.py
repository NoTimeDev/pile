from typing import cast
from lexer import Token, lex
from past import *
import os 
from sys import exit

class Parser:
    def __init__(self, FileName: str, Tokens: list[Token], stdpath: str, main: bool = True) -> None:
        self.Tokens: list[Token] = Tokens 
        self.FileName: str = FileName
        self.pos: int = 0
        self.stdpath: str = os.path.abspath(stdpath)
        self.Included: list[str] = [os.path.abspath(self.FileName)]
        self.Includes: list[Program] = []
        self.MacroDef: dict[str, MacroDef] = {}
        self.MacroUse: list[Macro] = []
        self.Main: bool = main

    def ctoken(self) -> Token:
        return self.Tokens[self.pos]

    def ctokenkind(self) -> str:
        return self.ctoken().Kind
    
    def peek_kind(self, count: int) -> str: 
        if self.pos + count < len(self.Tokens):
            return self.Tokens[self.pos+count].Kind
        else: return ""
    
    def advance(self) -> Token:
        tk = self.ctoken()
        if self.is_eof():
            print(f"Pile:{self.FileName}:{tk.Line}:[{tk.Start}:{tk.End}]: Unexpected EOF")
            exit(1)
        else:
            self.pos+=1
            return tk 

    def expect(self, Kind: str, expected: str, Value: Optional[str] = None) -> Token:
        tk = self.advance()
        if tk.Kind != Kind:
            print(f"Pile:{self.FileName}:{tk.Line}:[{tk.Start}:{tk.End}]: Exepected {expected} but got '{tk.Value}'")
            exit(1)
        if Value != None and tk.Value != Value:
            print(f"Pile:{self.FileName}:{tk.Line}:[{tk.Start}:{tk.End}]: Exepected {expected} but got '{tk.Value}'")
            exit(1)
        return tk 

    def is_eof(self) -> bool:
        return self.ctokenkind() == "EOF"

    def parse_type(self) -> Type:
        match self.ctokenkind():
            case 'Type':
                tp: Token = self.advance()
                return Primative(Line=tp.Line, Start=tp.Start, End=tp.End, Name=tp.Value) 
            case 'Id':
                tp: Token = self.advance()
                return UserDef(Line=tp.Line, Start=tp.Start, End=tp.End, Name=tp.Value) 
            case "Star":
                tk = self.advance()
                type_ = self.parse_type()
                return Pointer(
                    Line=tk.Line,
                    Start=tk.Start,
                    End=type_.End,
                    To=type_
                )
            case 'OpenBrack':
                return self.parse_array()
            case "Func":
                return self.parse_functionptr()
            case _:
                tk = self.advance()
                print(f"Pile:{self.FileName}:{tk.Line}:[{tk.Start}:{tk.End}]: expected type but recived '{tk.Value}'")
                exit(1)

    def parse_functionptr(self) -> FuncPointer:
        Name = self.advance()
        Params: list[Type] = []

        self.expect("OpenParen", "'('")
        while self.ctokenkind() != "CloseParen":
            ptype = self.parse_type()
            if self.ctokenkind() != 'CloseParen':
                self.expect("Comma", "Expected a comma")
            Params.append(ptype)

        self.advance()
        self.expect("Arrow", "'->'")
        rettype = self.parse_type()
        return FuncPointer(
            Line=Name.Line,
            Start=Name.Start,
            End=Name.End, 
            Paramaters=Params, 
            RetType=rettype, 
        )


    def parse_array(self) -> Type:
        tk = self.advance()
        if self.ctokenkind() == "CloseBrack":
            self.advance()
            tp = self.parse_type()
            return ArrayPointer(
                Line=tk.Line,
                Start=tk.Start,
                End=tp.End,
                Of=tp
            )
        size = self.expect("ConstInt", "a int")
        
        self.expect("CloseBrack", "a ']'")
        tp = self.parse_type()
        return Array(
            Line=tk.Line,
            Start=tk.Start,
            End=tp.End,
            Size=int(size.Value),
            Of=tp
        )

    def parse_id(self) -> Expr:
        Name = self.advance()
        return Identifer(
            Line=Name.Line,
            Start=Name.Start,
            End=Name.End,
            Name=Name.Value 
        )

    def parse_address_of(self) -> Expr:
        tk = self.advance()
        Name = self.expect("Id", "an identifer")
        return AddressOf(
            Line=tk.Line,
            Start=tk.Start,
            End=Name.End,
            Name=Name.Value
        )
    def parse_expr(self) -> Expr:
        match self.ctokenkind():
            case 'ConstInt':
                tk = self.advance()
                return Int(Line=tk.Line, Start=tk.Start, End=tk.End, Value=int(tk.Value))
            case 'Char':
                tk = self.advance()
                return Char(Line=tk.Line, Start=tk.Start, End=tk.End, Value=tk.Value)
            case "Plus" | "Star" | "Slash" | "Mod" | "Sub" | "LessThan" | "MoreThan" | "LessThanEq" | "MoreThanEq" | "Eq" | "NotEq":
                tk = self.advance()
                return Operator(Line=tk.Line, Start=tk.Start, End=tk.End, Value=tk.Value)
            case "And" | "Or" | "Xor" | "Not" | "Shl" | "Shr": 
                tk = self.advance()
                return BitOperator(Line=tk.Line, Start=tk.Start, End=tk.End, Value=tk.Value)
            case "Id":
                tk = self.advance()
                return Identifer(Line=tk.Line, Start=tk.Start, End=tk.End, Name=tk.Value)
            case "OpenBrack":
                tk = self.advance()
                addr = False 
                if self.ctokenkind() == "Address":
                    addr = True 
                    self.advance()
                self.expect("CloseBrack", "a ']'")
                return Index(
                    Line=tk.Line,
                    Start=tk.Line,
                    End=tk.End,
                    Addr=addr
                )
            case "Bang":
                tk = self.advance()
                return Bang(Line=tk.Line, Start=tk.Start, End=tk.End)
            case "Address":
                return self.parse_address_of()
            case "Deref":
                tk = self.advance()
                return Deref(Line=tk.Line, Start=tk.Start, End=tk.End)
            case "String":
                tk = self.advance()
                return String(Line=tk.Line, Start=tk.Start, End=tk.End, Value=tk.Value)
            case "Drop" | "Dup" | "Swap":
                tk = self.advance()
                return StackOp(Line=tk.Line, Start=tk.Start, End=tk.End, Value=tk.Value)
            case "If":
                return self.parse_if()
            case "Let":
                return self.parse_let()
            case "SizeOf":
                tk = self.advance()
                self.expect("OpenParen", "a '('")
                tp = self.parse_type()
                self.expect("CloseParen", "a ')'")
                return SizeOf(Line=tk.Line, Start=tk.Start, End=tp.End, tp=tp)
            case "As":
                tk = self.advance()
                tp = self.parse_type()
                return As(
                    Line=tk.Line,
                    Start=tk.Start,
                    End=tp.End,
                    AsType=tp
                )
            case "Dot":
                return self.parse_dot()
            case "Mid":
                tk = self.advance()
                m = Macro(
                    Line=tk.Line,
                    Start=tk.Start,
                    End=tk.End,
                    Expr=True,
                    Name=tk.Value
                )
                self.MacroUse.append(m)
                return m
            case _:
                tk = self.advance()
                print(f"Pile:{self.FileName}:{tk.Line}:[{tk.Start}:{tk.End}]: expected expr but recived '{tk.Value}'")
                exit(1) 

    def parse_dot(self) -> Dot:
        tk = self.advance()
        Name = self.expect("Id", "an identifer")
        return Dot(
            Line=tk.Line,
            Start=tk.Start,
            End=tk.End,
            Name=Name.Value,
            Addr=True if len(tk.Value) == 2 else False
        )

    def parse_if(self) -> If:
        tk = self.advance()
        Cond: list[Expr] = []
        Body: list[Stmt] = []
        while self.ctokenkind() != "Then":
            Cond.append(self.parse_expr())
        self.advance()
        while not self.ctokenkind() in ["Else", "Elif", "End"]:
            Body.append(self.parse_stmt())
        Alternate = None 
        if self.ctokenkind() == "Elif":
            Alternate = self.parse_if()
        elif self.ctokenkind() == "Else":
            Alternate = self.parse_else()
        else:
            self.advance()
        return If(
            Line=tk.Line,
            Start=tk.Line,
            End=tk.End,
            Cond=Cond,
            Consequence=Body,
            Alternate=Alternate
        )
    def parse_else(self) -> Else:
        tk = self.advance()
        Body: list[Stmt] = []
        while self.ctokenkind() != "End":
            Body.append(self.parse_stmt())
        self.advance()
        return Else(
            Line=tk.Line,
            Start=tk.Start,
            End=tk.End,
            Consequence=Body
        )
    def parse_extern(self) -> Extern:
        self.advance()
        Name = self.expect("Id", "an identifer")
        Params: list[Type] = []

        self.expect("OpenParen", "'('")
        while self.ctokenkind() != "CloseParen":
            ptype = self.parse_type()
            if self.ctokenkind() != 'CloseParen':
                self.expect("Comma", "Expected a comma")
            Params.append(ptype)
        self.advance()
        self.expect("Arrow", "'->'")
        rettype = self.parse_type()
        return Extern(
            Line=Name.Line,
            Start=Name.Start,
            End=Name.End, 
            Name=Name.Value,
            Paramaters=Params, 
            RetType=rettype 
        )
    def parse_function(self) -> Function:
        self.advance()
        Name = self.expect("Id", "an identifer")
        Params: list[ParamNode] = []

        self.expect("OpenParen", "'('")
        while self.ctokenkind() != "CloseParen":
            ptype = self.parse_type()
            pname = self.expect("Id", "an identifer")
            if self.ctokenkind() != 'CloseParen':
                self.expect("Comma", "Expected a comma")
            Params.append(
                ParamNode(
                    Line=ptype.Line, 
                    Start=ptype.Start, 
                    End=pname.End, 
                    Name=pname.Value,
                    Type_=ptype
                )
            )

        self.advance()
        self.expect("Arrow", "'->'")
        rettype = self.parse_type()
        Body: list[Stmt] = []
        while self.ctokenkind() != "End":
            Body.append(self.parse_stmt())
        self.advance()
        return Function(
            Line=Name.Line,
            Start=Name.Start,
            End=Name.End, 
            Name=Name.Value,
            Paramaters=Params, 
            RetType=rettype, 
            Body=Body,
        )

    def parse_stmt(self) -> Stmt:
        match self.ctokenkind():
            case "Ret":
                tk = self.advance()
                return RetStmt(Line=tk.Line, Start=tk.Start, End=tk.End)
            case "Var":
                return self.parse_var() 
            case "Assing":
                return self.parse_assing()
            case "PtrAssing":
                tk = self.advance()
                return PtrAssing(Line=tk.Line, Start=tk.Start, End=tk.End)
            case "While":
                return self.parse_while()
            case "Break":
                tk = self.advance()
                return Break(Line=tk.Line, Start=tk.Start, End=tk.End)
            case "Mid":
                tk = self.advance()
                m = Macro(
                    Line=tk.Line,
                    Start=tk.Start,
                    End=tk.End,
                    Expr=False,
                    Name=tk.Value
                )
                self.MacroUse.append(m)
                return m 
            case _:
                expr = self.parse_expr()
                return StmtExpr(Line=expr.Line, Start=expr.Start, End=expr.End, Expr_=expr)
       
    def parse_let(self) -> Expr:
        tk = self.advance()
        Names: dict[str, dict] = {} 
        while self.ctokenkind() != "In":
            Names.update({self.expect("Id", "an identifer").Value : {}})
        self.advance()
        Body: list[Stmt] = []
        while self.ctokenkind() != "End":
            Body.append(self.parse_stmt())
        self.advance()
        
        return Let(
            Line=tk.Line,
            Start=tk.Start,
            End=tk.End,
            Body=Body,
            Names=Names,
        ) 
    def parse_while(self) -> Stmt:
        tk = self.advance()
        Cond: list[Expr] = []
        while self.ctokenkind() != "Do":
            Cond.append(self.parse_expr())
        self.advance()
        Body: list[Stmt] = []
        while self.ctokenkind() != "End":
            Body.append(self.parse_stmt())
        self.advance()
        return While(
            Line=tk.Line,
            Start=tk.Start,
            End=tk.End,
            Cond=Cond,
            Body=Body
        )
    def parse_assing(self) -> Stmt:
        tk = self.advance()
        Name = self.expect("Id", "an identifer")
        return Assing(
            Line=tk.Line,
            Start=tk.Start,
            End=Name.End,
            Name=Name.Value
        )

    def parse_include(self):
        tk = self.advance()
        FilePath = self.expect("String", "a string") 

        PathFiles = [f for f in os.listdir(self.stdpath) if os.path.isfile(os.path.join(self.stdpath, f))]
        LocalFiles = [f for f in os.listdir(os.path.dirname(os.path.abspath(self.FileName))) if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(self.FileName)), f))]
        
        AbsPath = None 
        for i in LocalFiles:
            if i.endswith(".pile"):
                if i[:-5] == FilePath.Value:
                    AbsPath = os.path.abspath(os.path.dirname(os.path.abspath(self.FileName))) + "/" + i 
                    break 
        
        if AbsPath == None:
            for i in PathFiles:
                if i.endswith(".pile"):
                    if i[:-5] == FilePath.Value:
                        AbsPath = os.path.abspath(self.stdpath) + "/" + i 
                        break 
            
        if AbsPath == None:
            print(f"Pile:{self.FileName}:{tk.Line}:[{tk.Start}:{tk.End}]: '{FilePath.Value}' does not exist")
            exit(1)

        if not AbsPath in self.Included:
            self.Included.append(AbsPath)
            old = os.getcwd()
            os.chdir(os.path.dirname(AbsPath))
    
             
            code = open(AbsPath, 'r').read()
            Tokens = lex(AbsPath, code)

            pclass = Parser(FilePath.Value+".pile", Tokens, self.stdpath, False)
            pclass.Included = self.Included
            pclass.Includes = self.Includes
            pclass.MacroDef = self.MacroDef
            pclass.MacroUse = self.MacroUse
            ast = pclass.parse()

            ast.FileName = FilePath.Value+".pile"
            ast.Includes = [] 
            self.Includes.append(ast)
            os.chdir(old)
       
    def parse_var(self) -> Stmt:
        self.advance()
        type_ = self.parse_type()
        Name = self.expect("Id", "an identifer")
        return Var(
            Line=Name.Line,
            Start=Name.Start,
            End=Name.End,
            Type_=type_,
            Name=Name.Value
        )

    def parse_struct(self) -> Stmt:
        tk = self.advance()
        Name = self.expect("Id", "an identifer")
        Fields: dict[str, dict] = {} 
        while self.ctokenkind() != "End": 
            tp = self.parse_type()
            fName = self.expect("Id", "an identifer")
            if Fields.get(fName.Value) != None:
                print(f"Pile:{self.FileName}:{fName.Line}:[{fName.Start}:{fName.End}]: '{fName.Value}' already defined")
                exit(1)
            Fields[fName.Value] = {"Type" : tp}
        self.advance()
        return Struct(
            Line=tk.Line,
            Start=tk.Start,
            End=tk.End,
            Name=Name.Value,
            Fields=Fields
        )
    def parse_base(self) -> Stmt:
        match self.ctokenkind():
            case "Func":
                return self.parse_function()
            case "Include":
                return cast(Stmt, self.parse_include())
            case "Var":
                return self.parse_var() 
            case "Extern":
                return self.parse_extern()
            case "Struct":
                return self.parse_struct()
            case "Macro":
                return cast(Stmt, self.parse_macrodef())
            case _:
                tk = self.ctoken()
                print(f"Pile:{self.FileName}:{tk.Line}:[{tk.Start}:{tk.End}]: expected stmt but recived '{tk.Value}'")
                exit(1)

    def parse_macrodef(self):
        tk = self.advance()
        Name = self.expect("Mid", "a @identifer")
        Expr = True 
        Body: list[Stmt] = []
        while self.ctokenkind() != "End":
            stmt = self.parse_stmt()
            if stmt.Kind != "StmtExpr":
                Expr = False
            Body.append(stmt)
        self.advance()
        
        if self.MacroDef.get(Name.Value) != None:
            print(f"Pile:{self.FileName}:{tk.Line}:[{tk.Start}:{tk.End}]: '{Name.Value}' macro already exists")
            exit(1)
       
        self.MacroDef[Name.Value] = MacroDef(
            Line=tk.Line,
            Start=tk.Start,
            End=tk.End,
            Body=Body,
            Name=Name.Value,
            Expr=Expr 
        )

    def parse(self) -> Program:
        prog: Program = Program(Line=0, Start=0, End=0, FileName= self.FileName, Functions=[], Vars=[], Externs=[], Includes=[], Structs=[])
        while not self.is_eof():
            stmt = self.parse_base()
            if stmt != None:
                match stmt.Kind:
                    case "Function":
                        prog.Functions.append(cast(Function, stmt))
                    case "Extern":
                        prog.Externs.append(cast(Extern, stmt))
                    case "Var":
                        prog.Vars.append(cast(Var, stmt)) 
                    case "Struct":
                        prog.Structs.append(cast(Struct, stmt))
                    case _:
                        print("Unhandled node papa!")
        prog.Includes = self.Includes
        if self.Main == True:
            for node in self.MacroUse:
                if self.MacroDef.get(node.Name) == None:
                    print(f"Pile:{self.FileName}:{node.Line}:[{node.Start}:{node.End}]: '{node.Name}' macro does not exist")
                    exit(1)
                macro = self.MacroDef[node.Name]
                if node.Expr == True and macro.Expr == False:
                    print(f"Pile:{self.FileName}:{node.Line}:[{node.Start}:{node.End}]: Macro is a Stmt but expected a Expr")
                    exit(1)
                node.Body = macro.Body
        return prog 
