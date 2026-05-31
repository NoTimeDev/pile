from dataclasses import dataclass, field
from typing import Any, List, Optional, Union
from sys import exit

@dataclass
class Type:
    Kind: str 
    Line: int 
    Start: int
    End: int 

@dataclass
class Stmt:
    Kind: str
    Line: int 
    Start: int
    End: int 

@dataclass
class Expr:
    Kind: str
    Line: int 
    Start: int
    End: int 

@dataclass
class Primative(Type):
    Kind: str = field(init=False, default="Primative") 
    Name: str 

@dataclass
class Pointer(Type):
    Kind: str = field(init=False, default="Pointer")
    To: Type 

@dataclass
class FuncPointer(Type):
    Kind: str = field(init=False, default="FuncPointer")
    Paramaters: List[Type]
    RetType: Type

@dataclass
class Array(Type):
    Kind: str = field(init=False, default="Array")
    Of: Type
    Size: int 

@dataclass
class ArrayPointer(Type):
    Kind: str = field(init=False, default="ArrayPointer")
    Of: Type

@dataclass
class UserDef(Type):
    Kind: str = field(init=False, default="UserDef")
    Name: str 

@dataclass
class Int(Expr):
    Kind: str = field(init=False, default="Int") 
    Value: int 

@dataclass
class Char(Expr):
    Kind: str = field(init=False, default="Char") 
    Value: str

@dataclass
class String(Expr):
    Kind: str = field(init=False, default="String")
    Value: str 
 
@dataclass
class Identifer(Expr):
    Kind: str = field(init=False, default="Identifier") 
    Name: str 

@dataclass
class Operator(Expr):
    Kind: str = field(init=False, default="Operator") 
    Value: str 

@dataclass
class BitOperator(Expr):
    Kind: str = field(init=False, default="BitOperator") 
    Value: str 
    Size: int = field(init=False, default=0)

@dataclass
class Index(Expr):
    Kind: str = field(init=False, default="Index")
    Addr: bool 
    Size: int = field(init=False, default=1)

@dataclass
class SizeOf(Expr):
    Kind: str = field(init=False, default="SizeOf") 
    tp: Type
    size: int = field(init=False, default=0)

@dataclass 
class StackOp(Expr):
    Kind: str = field(init=False, default="StackOp") 
    Value: str 

@dataclass
class Dot(Expr):
    Kind: str = field(init=False, default="Dot")
    Name: str 
    Addr: bool
    Offset: int = field(init=False, default=0)
    Size: int = field(init=False, default=0)

@dataclass
class Bang(Expr):
    Kind: str = field(init=False, default="Bang")
    ShouldPush: bool = field(init=False, default=False)

@dataclass 
class As(Expr):
    Kind: str = field(init=False, default="As")
    AsType: Type 

@dataclass
class Deref(Expr):
    Kind: str = field(init=False, default="Deref")
    Size: int = field(init=False, default=0)
@dataclass
class StmtExpr(Stmt):
    Kind: str = field(init=False, default="StmtExpr") 
    Expr_: Expr 

@dataclass
class RetStmt(Stmt):
    Kind: str = field(init=False, default="Ret") 

@dataclass
class While(Stmt):
    Kind: str = field(init=False, default="While")
    LScope: Any = field(init=False, default=1) 
    Cond: list[Expr]
    Body: list[Stmt]

@dataclass
class Let(Expr):
    Kind: str = field(init=False, default="Let") 
    LScope: Any = field(init=False, default=1) 
    Body: list[Stmt]
    Names: dict[str, dict]

@dataclass
class ParamNode(Stmt):
    Kind: str = field(init=False, default="ParmaNode") 
    Name: str
    Type_: Type 

@dataclass 
class If(Expr):
    LScope: Any = field(init=False, default=1) 
    Kind: str = field(init=False, default="If")
    Cond: list[Expr]
    Consequence: list[Stmt]
    Alternate: Optional[Else | If]

@dataclass 
class Else(Expr):
    LScope: Any = field(init=False, default=1) 
    Kind: str = field(init=False, default="ElIf")
    Consequence: list[Stmt]

@dataclass
class Assing(Stmt):
    Kind: str = field(init=False, default="Assing")
    Size: int = field(init=False, default=0)
    Name: str 
@dataclass
class AddressOf(Expr):
    Kind: str = field(init=False, default="AddressOf")
    Name: str 

@dataclass
class PtrAssing(Stmt):
    Kind: str = field(init=False, default="PtrAssing")
    Size: int = field(init=False, default=0)

@dataclass
class Extern(Stmt):
    Kind: str = field(init=False, default="Extern")
    Name: str 
    Paramaters: List[Type]
    RetType: Type

@dataclass
class Var(Stmt):
    Kind: str = field(init=False, default="Var")
    Name: str 
    Type_: Type

@dataclass
class Struct(Stmt):
    Kind: str = field(init=False, default="Struct")
    Name: str
    Fields: dict[str, dict]

@dataclass
class Function(Stmt):
    Kind: str = field(init=False, default="Function") 
    Name: str 
    Paramaters: list[ParamNode]
    RetType: Type
    Body: list[Stmt]
@dataclass
class Break(Stmt):
    Kind: str = field(init=False, default="Break")

@dataclass
class Macro(Stmt, Expr):
    Kind: str = field(init=False, default="Macro")
    Body: list[Stmt] = field(init=False, default_factory=list[Stmt])
    Expr: bool
    Name: str

@dataclass 
class MacroDef(Stmt):
    Kind: str = field(init=False, default="MacroDef")
    Body: list[Stmt]
    Name: str 
    Expr: bool 
    
@dataclass
class Program(Stmt):
    Kind: str = field(init=False, default="Program")
    FileName: str 
    Functions: list[Function]
    Externs: list[Extern]
    Vars: list[Var]
    Includes: list[Program] 
    Structs: list[Struct] 
