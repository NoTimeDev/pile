from dataclasses import dataclass
from sys import exit

@dataclass 
class Token:
    Kind: str 
    Value: str 
    Line: int 
    Start: int 
    End: int


def lex(filename: str, source: str) -> list[Token]:
    tokens: list[Token] = []

    line: int = 1
    col: int = 1 
    pos: int = 0

    length: int = len(source)

    skips: list[str] = [' ', '\r', '\t']
    simpletokens: dict[str, str] = {
        "(" : "OpenParen",
        ")" : "CloseParen",
        "[" : "OpenBrack",
        "]" : "CloseBrack",
        "->" : "Arrow",
        "!" : "Bang",
        ".*" : "Deref",
        "=" : "Assing",
        "&" : "Address",
        "*=" : "PtrAssing",
        "." : "Dot",
        ".&" : "Dot",
        
        "," : "Comma",
        "-" : "Sub",
        "+" : "Plus",
        "*" : "Star",
        "/" : "Slash",
        "%" : "Mod",
        "<" : "LessThan",
        ">" : "MoreThan",
        "<=" : "LessThanEq",
        ">=" : "MoreThanEq",
        "==" : "Eq",
        "!=" : "NotEq",
        
        "and" : "And",
        "or" : "Or",
        "xor" : "Xor",
        "not" : "Not",
        "shl" : "Shl",
        "shr" : "Shr",
       
        "if" : "If",
        "elif" : "Elif",
        "else" : "Else",
        "while" : "While",
        "then" : "Then",
        "do" : "Do",

        "dup" : "Dup",
        "swap" : "Swap",
        "drop" : "Drop",

        "struct" : "Struct",
        "break" : "Break",
        "macro" : "Macro",

        "include" : "Include",
        "extern" : "Extern",
        "as" : "As",
        "var" : "Var",
        "func" : "Func",
        "let" : "Let",
        "in" : "In",
        "ret" : "Ret",
        "end" : "End",

        "@sizeof" : "SizeOf",

        "void" : "Type",
        "u64" : "Type",
        "u32" : "Type",
        "u16" : "Type",
        "u8" : "Type",
    }

    def matcht(m: str) -> list[str]:
        keys = simpletokens.keys()
        matches = []
        for i in keys:
            if i.startswith(m):
                matches.append(i)
        
        matches.sort(key=len, reverse=True)
        return matches

    while length > pos:
        if source[pos] in skips:
            pos+=1; col+=1; 
        elif source[pos] == '\n':
            line+=1; pos+=1; col = 1;
        else:
            matches = matcht(source[pos])
            if (source[pos].isalpha() or source[pos] == '_'):
                Id: str = ""
                start: int = col
                while length > pos and (source[pos].isalnum() or source[pos] == '_'):
                    Id+=source[pos]
                    pos+=1; col+=1;
                if simpletokens.get(Id) == None:
                     tokens.append(
                        Token("Id", Id, line, start, col-1)
                    )
                else:
                    tokens.append(
                        Token(simpletokens[Id], Id, line, start, col-1)
                    )
            elif source[pos] == '#':
                while length > pos and source[pos] != '\n':
                    pos+=1; col+=1
            elif source[pos].isdigit():
                Number: str = ""
                start: int = col
                while length > pos and source[pos].isdigit():
                    Number+=source[pos]
                    pos+=1; col+=1; 
                tokens.append(
                    Token("ConstInt", Number, line, start, col-1)
                )
            elif source[pos] == '"' or source[pos] == "'":
                String: str = ""
                char: str = source[pos]
                start: int = col
                pos+=1;
                col+=1
                while length > pos and source[pos] != char:
                    if source[pos] == '\n':
                        print(f"Pile:{filename}:{line}:[{col}:{col}]: untermiated string")
                        exit(1)
                    elif source[pos] == '\\':
                        pos+=1 
                        col+=1
                        if not (length > pos):
                            print(f"Pile:{filename}:{line}:[{col}:{col}]: untermiated string")
                            exit(1)
                        match source[pos]:
                            case '0':
                                String+="\0"
                                pos+=1
                                col+=1
                            case 'n':
                                String+="\n"
                                pos+=1 
                                col+=1
                            case 't':
                                String+="\t"
                                pos+=1 
                                col+=1
                            case 'r':
                                String+="\r"
                                pos+=1 
                                col+=1
                            case '"':
                                String+="\""
                                pos+=1 
                                col+=1
                            case "'":
                                String+="\'"
                                pos+=1 
                                col+=1
                            case '\\':
                                String+="\\"
                                pos+=1 
                                col+=1
                            case _:
                                print(f"Pile:{filename}:{line}:[{col}:{col}]: Invalid escape code")
                                exit(1)
                    else:
                        String+=source[pos]
                        pos+=1
                        col+=1
                pos+=1
                col+=1
                if char == "'":
                    if len(String) != 1:
                        print(f"Pile:{filename}:{line}:[{col}:{col}]: char must be 1 byte!")
                        exit(1)
                    tokens.append(
                        Token("Char", String, line, start, col-1)
                    )   
                else:
                    tokens.append(
                        Token("String", String, line, start, col-1)
                    )
            elif source[pos] == "@":
                Macro: str = "@"
                start: int = col
                pos+=1; col+=1
                while length > pos and source[pos].isalnum() or source[pos] == '_':
                    Macro+=source[pos]
                    pos+=1; col+=1;
                if simpletokens.get(Macro) == None:
                     tokens.append(
                        Token("Mid", Macro, line, start, col-1)
                    )
                else:
                    tokens.append(
                        Token(simpletokens[Macro], Macro, line, start, col-1)
                    )

            elif len(matches) != 0:
                found = False 
                for i in matches:
                    if length > len(i)+pos:
                        if source[pos:pos+len(i)] == i:
                            tokens.append(
                                Token(simpletokens[i], i, line, col, col+len(i)-1)
                            )
                            found = True 
                            pos+=len(i); col+=len(i)
                            break
                if found == False:
                    print(f"Pile:{filename}:{line}:[{col}:{col}]: unkown token '{source[pos]}'")
                    exit(1)

            else:
                print(f"Pile:{filename}:{line}:[{col}:{col}]: unkown token '{source[pos]}'")
                exit(1)
    tokens.append(
        Token("EOF", "", line, col, col)
    )
    return tokens
