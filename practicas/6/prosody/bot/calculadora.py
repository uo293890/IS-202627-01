"""Aritmetica limitada: no interpreta nombres, llamadas ni atributos de Python."""
import ast
import math
import operator

BINARIOS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,
          ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,
          ast.Mod:operator.mod,ast.Pow:operator.pow}


def calcular(expresion):
    if not expresion.strip() or len(expresion)>256:
        raise ValueError('expresion vacia o demasiado larga')
    try:raiz=ast.parse(expresion,mode='eval')
    except (SyntaxError,RecursionError):raise ValueError('expresion no valida') from None

    def evaluar(nodo,profundidad=0):
        if profundidad>20:raise ValueError('expresion demasiado anidada')
        if isinstance(nodo,ast.Constant) and type(nodo.value) in (int,float):
            valor=nodo.value
        elif isinstance(nodo,ast.UnaryOp) and isinstance(nodo.op,(ast.UAdd,ast.USub)):
            valor=evaluar(nodo.operand,profundidad+1)
            if isinstance(nodo.op,ast.USub):valor=-valor
        elif isinstance(nodo,ast.BinOp) and type(nodo.op) in BINARIOS:
            a=evaluar(nodo.left,profundidad+1);b=evaluar(nodo.right,profundidad+1)
            if isinstance(nodo.op,ast.Pow):
                if abs(b)>1000 or (abs(a)>1 and b>0 and b*math.log2(abs(a))>4096):
                    raise ValueError('potencia demasiado grande')
            try:valor=BINARIOS[type(nodo.op)](a,b)
            except (ArithmeticError,ValueError):raise ValueError('operacion no valida') from None
        else:raise ValueError('solo se permiten numeros y operadores aritmeticos')
        if type(valor) not in (int,float) or (isinstance(valor,float) and not math.isfinite(valor)):
            raise ValueError('resultado no real o no finito')
        if isinstance(valor,int) and valor.bit_length()>4096:raise ValueError('resultado demasiado grande')
        return valor

    return evaluar(raiz.body)
