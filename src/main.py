from platform import node
import re
import sys
import ply.lex as lex
import ply.yacc as yacc

# Lexing code

keywords = {
  'let': 'LET',
  'func': 'FUNC',
  'if': 'IF',
  'else': 'ELSE',
  'while': 'WHILE',
  'for': 'FOR',
  'return': 'RETURN',
  'print': 'PRINT',
  'true': 'TRUE',
  'false': 'FALSE',
  'array': 'ARRAY',
  'int': 'INT_TYPE',
  'float': 'FLOAT_TYPE',
}

literals = [';', '(', ')', '{', '}', ','] # Special symbols

tokens = tuple(keywords.values()) + ('MEMORY', 'IDENTIFIER', 'INTEGER', 'FLOAT', 'ASSIGN',
                                     'PLUS', 'MINUS', 'MULTIPLY', 
                                     'DIVIDE', 'MODULO', 'EQUALS', 'NOTEQUALS', 
                                     'LESSTHAN', 'GREATERTHAN', 'LESSTHANEQUAL'
                                     , 'GREATERTHANEQUAL', 'STRING')

#Operators
t_PLUS = r'\+'
t_MINUS = r'-'
t_MULTIPLY = r'\*'
t_DIVIDE = r'/'
t_MODULO = r'%'
t_EQUALS = r'=='
t_ASSIGN = r'=' 
t_NOTEQUALS = r'!='
t_LESSTHAN = r'<'
t_GREATERTHAN = r'>'
t_LESSTHANEQUAL = r'<='
t_GREATERTHANEQUAL = r'>='

t_MEMORY = r'@memory\b'
t_ignore = ' \t\r'


def t_FLOAT(t):
    r'\d+\.\d+'
    t.value = float(t.value)
    return t

def t_INTEGER(t):
    r'\d+'
    t.value = int(t.value)
    return t

def t_IDENTIFIER(t):
  r'[A-Za-z_][A-Za-z0-9_]*'
  t.type = keywords.get(t.value, 'IDENTIFIER')
  return t

def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)

def t_COMMENT(t):
    r'//.*'
    pass

def t_STRING(t):
    r'"[^"]*"'
    # Strip the surrounding quotes to get the actual value
    t.value = t.value[1:-1]
    return t

def t_error(t):
    if t.value[0] == '"':
        print(f"Error: malformed string at line {t.lineno}")
        sys.exit(0)

    print(f"Error: unexpected token ‘{t.value[0]}’ at line {t.lineno}") #Retrieves first unrecognized character from line number maintained by the lexer
    sys.exit(0)

lexer = lex.lex()

# Parser START
start = 'program'

precedence = (
  ('left', 'EQUALS', 'NOTEQUALS', 'LESSTHAN', 'GREATERTHAN',
   'LESSTHANEQUAL', 'GREATERTHANEQUAL'),
  ('left', 'PLUS', 'MINUS'),
  ('left', 'MULTIPLY', 'DIVIDE', 'MODULO'),
  ('right', 'UMINUS'),
)

def p_program(p):
   'program : top_level_elements'
   p[0] = {
      'type': 'program', 
      'body': p[1]
   }

def p_top_level_elements_multiple(p):
   'top_level_elements : top_level_elements top_level_element'
   p[0] = p[1] + [p[2]]

def p_top_level_elements_empty(p):
   'top_level_elements : empty'
   p[0] = []

def p_top_level_element(p):
   '''top_level_element : decorator function_def 
                        | function_def 
                        | statement'''
   
   if len(p) == 3:
      p[0] = p[2]
      p[0]['memory'] = p[1]
   else:
      p[0] = p[1]

def p_decorator(p):
   "decorator : MEMORY '(' INTEGER unit ')'"
   p[0] = {
      'type': 'memory_annotation',
      'amount': p[3],
      'unit': p[4],
      'line': p.lineno(1)
   }


def p_unit(p):
   'unit : IDENTIFIER'
   
   valid_units = {
      'kb', 'Mb', 'Gb', 'Tb', 'Pb', 'Eb', 'Zb', 'Yb',
   }
   if p[1] not in valid_units:
      print(f"Error: invalid memory unit '{p[1]}' at line {p.lineno(1)}")
      sys.exit(0)

   p[0] = p[1]

def p_function_def(p):
   """function_def : FUNC IDENTIFIER '(' param_list_opt ')' block_stmt"""

   p[0] = {
        'type': 'function',
        'name': p[2],
        'params': p[4],
        'body': p[6],
        'memory': None,   #p_top_level_element() recognizes if a memory decorator is present and assigns it to this field
        'line': p.lineno(1)
    }

def p_param_list_opt_present(p):
    'param_list_opt : param_list'
    p[0] = p[1]

def p_param_list_opt_empty(p):
    'param_list_opt : empty'
    p[0] = []

def p_param_list_single(p):
    'param_list : IDENTIFIER'
    p[0] = [p[1]]

def p_param_list_multiple(p):
   "param_list : param_list ',' IDENTIFIER"
   p[0] = p[1] + [p[3]]

def p_empty(p):
   'empty :'
   p[0] = None

#Assig statement, Let x = expression   
def p_assing_stmt(p):
    'assing_stmt : LET IDENTIFIER ASSIGN expression'
    
    p[0] = {
        'type' : 'assignment',
        'target' : p[2],
        'value' : p[4],
        'line' : p.lineno(1)
    }
    
#Update statement, x = new expression
def p_update_stmt(p):
    'update_stmt : IDENTIFIER ASSIGN expression'
    p[0] = {
      'type': 'update',
      'target' : p[1],
      'value' : p[3],
      'line' : p.lineno(1)
    }

def p_for_loop(p):
    'for_loop : FOR "(" init_stmt expression ";" update_expr ")" block_stmt'
    p[0] = {
      'type': 'for',
      'init': p[3],
      'condition': p[4],
      'update': p[6],
      'body': p[8],
      'line': p.lineno(1)
    }

def p_init_stmt(p):
    '''init_stmt : assing_stmt ';'
                 | update_stmt ';'
                 | ';' '''
    p[0] = None if len(p) == 2 else p[1]

def p_update_expr(p):
    'update_expr : update_stmt'
    p[0] = p[1]
    
#Return statement, return expression
def p_return_stmt(p):
    '''return_stmt : RETURN expression
                   | RETURN'''
    if len(p) == 3:
        p[0] = {
            'type': 'return',
            'value': p[2],
            'line': p.lineno(1)
        }
    else:
        p[0] = {
            'type': 'return',
            'value': None,
            'line': p.lineno(1)
        }
    
#Expression statement, expression;
def p_expr_stmt(p):
    'expr_stmt : expression'
    p[0] = {
      'type': 'expression_statement',
      'expression' : p[1],
      "line" : p[1].get('line') if isinstance(p[1], dict) else None
    }
    
#Statement list, multiple statements
def p_statement_list_multiple(p):
    'statement_list : statement_list statement'
    p[0] = p[1] + [p[2]]
    
#statement list, empty statement   
def p_statement_list_empty(p):
    'statement_list : empty'
    p[0] = []
    
#Statement, can be assig, update, return, expression, print or block statement
def p_statement(p):
    '''statement : assing_stmt ';' 
                | update_stmt ';' 
                | return_stmt ';' 
                | expr_stmt ';' 
                | if_stmt 
                | for_loop
                | while_stmt
                | block_stmt'''
    p[0] = p[1]

def p_while_stmt(p):
  'while_stmt : WHILE "(" expression ")" block_stmt'
  p[0] = {
    'type': 'while',
    'condition': p[3],
    'body': p[5],
    'line': p.lineno(1)
  }

#Print statement, print(expression);
def p_expression_print(p):
    'expression : PRINT "(" expression ")"'
    p[0] = {
      'type' : 'print',
      'value' : p[3],
      'line' : p.lineno(1)
    }

# Binary Operations, which precedence is handled by the precedence tuple above.
def p_expression_binary(p):
    '''expression : expression PLUS expression
                  | expression MINUS expression
                  | expression MULTIPLY expression
                  | expression DIVIDE expression
                  | expression MODULO expression
                  | expression EQUALS expression
                  | expression NOTEQUALS expression
                  | expression LESSTHAN expression
                  | expression GREATERTHAN expression
                  | expression LESSTHANEQUAL expression
                  | expression GREATERTHANEQUAL expression'''
    p[0] = {
        'type': 'binary',
        'op': p[2],
        'left': p[1],
        'right': p[3],
        'line': p[1].get('line') if isinstance(p[1], dict) else p.lineno(2)
    }

# An expression can be a single term.
def p_expression_term(p):
    'expression : term'
    p[0] = p[1] 

# Negative Expresions
def p_expression_unary_minus(p):
    'expression : MINUS expression %prec UMINUS'
    p[0] = {'type': 'unary', 'op': '-', 'operand': p[2], 'line': p.lineno(1)}

# Terms are literals, identifiers, function calls, or parenthesized expressions.
def p_term_num_literal(p):
    'term : num_literal'
    p[0] = p[1]

def p_term_string(p):
    'term : STRING'
    p[0] = {
        'type': 'string',
        'value': p[1],
        'line': p.lineno(1)
    }

def p_term_bool_true(p):
    'term : TRUE'
    p[0] = {
        'type': 'boolean',
        'value': True,
        'line': p.lineno(1)
    }

def p_term_bool_false(p):
    'term : FALSE'
    p[0] = {
        'type': 'boolean',
        'value': False,
        'line': p.lineno(1)
    }

def p_term_identifier(p):
    'term : IDENTIFIER'
    p[0] = {
        'type': 'identifier',
        'name': p[1],
        'line': p.lineno(1)
    }

def p_term_function_call(p):
    'term : function_call'
    p[0] = p[1]

def p_term_array(p):
    'term : ARRAY "(" array_element_type "," expression ")"'
    p[0] = {
        'type': 'array',
        'element_type': p[3],
        'length': p[5],
        'line': p.lineno(1)
    }

def p_array_element_type(p):
    '''array_element_type : INT_TYPE
                          | FLOAT_TYPE'''
    p[0] = p[1]

def p_term_paren(p):
    'term : "(" expression ")"'
    p[0] = p[2]   # keep the inner expression; parentheses only group


# Numeric literals.
def p_num_literal_integer(p):
    'num_literal : INTEGER'
    p[0] = {
        'type': 'number',
        'value': p[1],
        'line': p.lineno(1)
    }

def p_num_literal_float(p):
    'num_literal : FLOAT'
    p[0] = {
        'type': 'number',
        'value': p[1],
        'line': p.lineno(1)
    }

# Function calls: name(args...)
def p_function_call(p):
    'function_call : IDENTIFIER "(" arg_list_opt ")"'
    p[0] = {
        'type': 'call',
        'callee': p[1],
        'args': p[3],
        'line': p.lineno(1)
    }

# Optional argument list.
def p_arg_list_opt_present(p):
    'arg_list_opt : arg_list'
    p[0] = p[1]

def p_arg_list_opt_empty(p):
    'arg_list_opt : empty'
    p[0] = []

# One or more arguments separated by commas.
def p_arg_list_single(p):
    'arg_list : expression'
    p[0] = [p[1]]

def p_arg_list_multiple(p):
    'arg_list : arg_list "," expression'
    p[0] = p[1] + [p[3]]
    
#Block statement, { statement_list }   
def p_block_stmt(p):
    'block_stmt :  "{" statement_list "}" '
    p[0] = {
      'type' : 'block',
      'statements' : p[2],
      'line' : p.lineno(1)
    }

#If statement, if (expression) block else_opt
def p_if_stmt(p):
    'if_stmt : IF "(" expression ")" block_stmt else_opt'
    p[0] = {
      'type' : 'if',
      'condition' : p[3],
      'then' : p[5],
      'else' : p[6],
      'line' : p.lineno(1)
    }
    
# Optional else statement, else block or empty   
def p_else_opt(p):
    '''else_opt : ELSE block_stmt
                | empty'''
    p[0] = p[2] if len(p) == 3 else None

# Parser END

def p_error(p):
    source = lexer.lexdata or ''
    code = re.sub(r'"[^"\n]*"|//[^\n]*', '', source)

    if p:
        prefix = code[:p.lexpos]

        if p.type == ')' and source[:p.lexpos].rstrip().endswith('@memory('):
            print(f"Error: malformed @memory annotation at line {p.lineno}")
            sys.exit(0)

        if p.type == '{' and prefix.count('(') > prefix.count(')'):
            print(f"Error: missing closing ')' at line {p.lineno}")
            sys.exit(0)

        if p.type == 'PRINT':
            previous_lines = source[:p.lexpos].splitlines()
            for line_number in range(len(previous_lines), 0, -1):
                previous_line = previous_lines[line_number - 1].split('//', 1)[0].strip()
                if previous_line:
                    if previous_line.startswith('let ') and not previous_line.endswith(';'):
                        print(f"Error: expected ‘;’ at line {line_number}")
                        sys.exit(0)
                    break

        print(f"Syntax error at line {p.lineno}: unexpected token {p.value!r}")
        sys.exit(0)
    else:
        if code.count('{') > code.count('}'):
            print("Error: missing closing '}'")
            sys.exit(0)

    print(f"Syntax error at end of input at line {lexer.lineno}")

    sys.exit(0)


parser = yacc.yacc()

# INTERPRETER CODE
class InterpreterError(Exception):
    pass

# Signals a function return and carries the return value
class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value

class Scope():
    # A parent will be None only if that parent is the global scope or the child is Global itself
    def __init__(self, parent=None):
        self.parent_scope = parent
        self.scope_vars = {}

    def define(self, name, value):
        if name in self.scope_vars:
            raise InterpreterError("Variable already defined.")
        self.scope_vars[name] = value


    def lookup(self, name):
        if name in self.scope_vars:
            return self.scope_vars[name]
        
        if self.parent_scope is not None:
            return self.parent_scope.lookup(name)
        raise InterpreterError("(undefined variable)")
    

    def assign(self, name, value):
        if name in self.scope_vars:
            self.scope_vars[name] = value
            return

        if self.parent_scope is not None:
            self.parent_scope.assign(name, value)
            return
        raise InterpreterError("Cannot assign to undefined variable.")  

class ScopeEnvironment:
    # By default the environment is the global scope
    def __init__(self, curr_scope=None):
        self.curr_scope = curr_scope

    def push_scope(self):
        child_scope = Scope(self.curr_scope)
        self.curr_scope = child_scope
        
        return child_scope

    def pop_scope(self):
        self.curr_scope = self.curr_scope.parent_scope

# RUN THE STUFF
global_scope = Scope(parent=None)
environ = ScopeEnvironment(global_scope)

unit_multiplier = {
    "kb": 1024, "mb": 1024 ** 2, "gb": 1024 ** 3, "tb": 1024 ** 4,
    "pb": 1024 ** 5, "eb": 1024 ** 6, "zb": 1024 ** 7, "yb": 1024 ** 8,
}

def process_mem_anots(node):
    unit = node["unit"].lower()
    amount = node["amount"]

    return amount*unit_multiplier[unit]

# Expression evaluation functions
# verify if a value is a number (int or float) and not a boolean
def is_number(val):
    return isinstance(val, (int, float)) and not isinstance(val, bool)

# Function to chech if two values are equal
def is_equal(val1, val2):
    if is_number(val1) and is_number(val2):
        return val1 == val2
    if type(val1) != type(val2):
        return False
    return val1 == val2

# Function to check if both operands are numbers for binary operations
def NumberCheck(op, left, right):
    if not (is_number(left) and is_number(right)):
        raise InterpreterError(f"Operator '{op}' requires numeric operands, got {type(left).__name__} and {type(right).__name__}.")

# Evaluate an expression node in the AST
def Evaluate_expression(node, env: ScopeEnvironment):
    node_type = node['type']
   
    if node_type == 'number':
      return node['value']
    elif node_type == 'boolean':
      return node['value']
    elif node_type == 'string':
      return node['value']
    elif node_type == 'identifier':
      return env.curr_scope.lookup(node['name'])
    elif node_type == 'array':
        length = Evaluate_expression(node['length'], env)
        if not isinstance(length, int) or isinstance(length, bool) or length < 0:
            raise InterpreterError("Array length must be a non-negative integer.")

        element_type = node['element_type']
        call_stack.allocate(length * 4)
        initial_value = 0 if element_type == 'int' else 0.0
        return [initial_value] * length
    elif node_type == 'unary':
        val = Evaluate_expression(node['operand'], env)
        if node['op'] == '-' and is_number(val):
            return -val
        raise InterpreterError(f"Unknown unary operator '{node['op']}'.")
    elif node_type == 'binary':
        left = Evaluate_expression(node['left'], env)
        right = Evaluate_expression(node['right'], env)
        op = node['op']
        
        if op == '+':
            if is_number(left) and is_number(right):
                return left + right
            if isinstance(left, str) and isinstance(right, str):
                return left + right
            raise InterpreterError(f"Operator '+' requires both operands to be numbers or strings, got {type(left).__name__} and {type(right).__name__}.")
        elif op == '-':
            NumberCheck(op, left, right)
            return left - right
        elif op == '*':
            NumberCheck(op, left, right)
            return left * right
        elif op == '/':
            NumberCheck(op, left, right)
            if right == 0:
                raise InterpreterError("(division by zero)")
            if isinstance(left, int) and isinstance(right, int):
                quotient = abs(left) // abs(right)
                return -quotient if (left < 0) != (right < 0) else quotient
            return left / right
        elif op == '%':
            NumberCheck(op, left, right)
            if right == 0:
                raise InterpreterError("Modulo by zero.")
            return left % right
        elif op == '==':
            return is_equal(left, right)
        elif op == '!=':
            return not is_equal(left, right)
        elif op in ('<', '>', '<=', '>='):
            NumberCheck(op, left, right)
            if op == '<':
                return left < right
            elif op == '>':
                return left > right
            elif op == '<=':
                return left <= right
            elif op == '>=':
                return left >= right
        elif op in ('&&', '||'):
            if not isinstance(left, bool) or not isinstance(right, bool):
                raise InterpreterError(f"Operator '{op}' requires boolean operands, got {type(left).__name__} and {type(right).__name__}.")
            if op == '&&':
                return left and right
            elif op == '||':
                return left or right
        else:
            raise InterpreterError(f"Unknown binary operator '{op}'.")
    elif node_type == 'call':
        return execute_function_call(node, env, function_registry, call_stack)
    else:
        raise InterpreterError(f"Unknown expression type '{node_type}'.")
    
# Control Flow & Statement Dispatcher

# I/O helper
#Formating a value for print(...)
def format_value(value):
    if isinstance(value, bool):   return 'true' if value else 'false'
    if isinstance(value, int):    return str(value)
    if isinstance(value, float):  return str(value)
    if isinstance(value, str):    return value
    if value is None:             return 'null'
    return str(value)

# Central Dispatcher
# Look at node['type'] and routes to the correct handler
def execute_statement(node, env):
    if node is None:
        return
    stmt_type = node.get('type')

    if   stmt_type == 'assignment':           execute_assignment(node, env)
    elif stmt_type == 'update':               execute_update(node, env)
    elif stmt_type == 'if':                   execute_if(node, env)
    elif stmt_type == 'while':                execute_while(node, env)
    elif stmt_type == 'for':                  execute_for(node, env)
    elif stmt_type == 'block':                execute_block(node, env)
    elif stmt_type == 'print':                execute_print(node, env)
    elif stmt_type == 'expression_statement': execute_expression_statement(node, env)
    elif stmt_type == 'return': execute_return(node, env)
    else:
        raise InterpreterError(f"Unknown statement type '{stmt_type}'.")

# Evaluate a return expression and signal function to stop executing
def execute_return(node, env):

    #Prevent ReturnSignal errors when return is used outside a function
    if call_stack.current() is None:
        raise InterpreterError("Return statement outside of function.")
    
    value = None

    if node.get('value') is not None:
        value = Evaluate_expression(node['value'], env)

    raise ReturnSignal(value)


# let x = expr;  -> declare in current scope 
def execute_assignment(node, env):
    value = Evaluate_expression(node['value'], env)
    env.curr_scope.define(node['target'], value)

# x = expr;  -> assign to nearest existing binding 
def execute_update(node, env):
    value = Evaluate_expression(node['value'], env)
    env.curr_scope.assign(node['target'], value)

#  if (cond) { ... } else { ... } 
def execute_if(node, env):
    cond = Evaluate_expression(node['condition'], env)
    if not isinstance(cond, bool):
        raise InterpreterError(
            f"if condition must be boolean, got {type(cond).__name__}")
    if cond:
        execute_block(node['then'], env)
    elif node.get('else') is not None:
        execute_block(node['else'], env)

#  while (cond) { ... } 
def execute_while(node, env):
    while True:
        cond = Evaluate_expression(node['condition'], env)
        if not isinstance(cond, bool):
            raise InterpreterError(
                f"while condition must be boolean, got {type(cond).__name__}")
        if not cond:
            break
        execute_block(node['body'], env)

#  for (init; cond; update) { ... } 
# The whole for-statement runs in its OWN scope so the loop
# variable declared by `init` is visible to `cond` and `update`.
def execute_for(node, env):
    env.push_scope()
    try:
        if node.get('init') is not None:
            execute_statement(node['init'], env)

        while True:
            cond = Evaluate_expression(node['condition'], env)
            if not isinstance(cond, bool):
                raise InterpreterError(
                    f"for condition must be boolean, got {type(cond).__name__}")
            if not cond:
                break
            execute_block(node['body'], env)
            execute_statement(node['update'], env)
    finally:
        env.pop_scope()

#  { statement_list }  -> fresh child scope 
def execute_block(node, env):
    env.push_scope()
    try:
        for stmt in node['statements']:
            execute_statement(stmt, env)
    finally:
        env.pop_scope()

#  print(...)  -> one line to stdout
def execute_print(node, env):
    value = Evaluate_expression(node['value'], env)
    print(format_value(value))

# expression statements
# In this grammar, `print(...)` parses as an expression node inside
# an expression_statement, so route it to the print handler here.
def execute_expression_statement(node, env):
    expr = node['expression']
    if isinstance(expr, dict) and expr.get('type') == 'print':
        execute_print(expr, env)
    else:
        Evaluate_expression(expr, env)

def parse(source):
  lexer.lineno = 1
  return parser.parse(source, lexer=lexer)

# To bind evaluated arguments to their function parameters 
def bind_parameters(function_def, argument_values):
    parameters = function_def['params']

    # Compare the number of provided arguments against the number of expected parameters
    if len(parameters) != len(argument_values):
        print("ERROR (wrong number of arguments)",file=sys.stderr)
        sys.exit(0)

    # Zip() pairs the parameters with the argument values 
    return dict(zip(parameters, argument_values))


# Create an isolated local environment for a function call 
def create_function_environment(function_def, argument_values):
    bindings = bind_parameters(function_def, argument_values)

    # Create a new scope for the function call, with no parent scope to ensure isolation
    function_scope = Scope(parent=None) 

    for name, value in bindings.items():
        function_scope.define(name, value)

    return ScopeEnvironment(function_scope)


# Create stacks to manage activation records for function calls
class CallStack:
    def __init__(self):
        self.frames = []

    #Adds a new function call with its environment and memory information
    def push(self, function_name, environment, memory_budget=None):
        frame = {
            'function': function_name,
            'environment': environment,
            'memory_budget': memory_budget,
            'memory_used': 0
        }
        self.frames.append(frame)
        return frame 

    def pop(self):
        return self.frames.pop()

    #Retrieve the current executing function's frame
    def current(self):
        return self.frames[-1] if self.frames else None

    # Record memory allocation and check the function's memory budget
    def allocate(self, size):
        frame = self.current()

        if frame is None:
            raise InterpreterError("Memory allocation outside a function.")

        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise InterpreterError("Invalid memory allocation size.")

        new_usage = frame['memory_used'] + size
        budget = frame['memory_budget']

        if budget is not None and new_usage > budget:
            raise InterpreterError("(memory budget exceeded)")

        frame['memory_used'] = new_usage

function_registry = {}
call_stack = CallStack()

# Execute a function body and handle its return value
def run_function(function_def, argument_values, call_stack):
    function_env = create_function_environment(function_def, argument_values)

    #Convert the function's memory annotation to bytes
    memory_annotation = function_def.get('memory')
    memory_budget = None 

    if memory_annotation is not None:
        memory_budget = process_mem_anots(memory_annotation) 

    call_stack.push(function_def['name'], function_env, memory_budget)

    try:
        execute_block(function_def['body'], function_env)
    except ReturnSignal as return_signal:
        return return_signal.value
    finally:
        call_stack.pop()

    return None  # If no return statement is encountered, return None

# Finds a registered function, evaluates its arguments, and executes it
def execute_function_call(call_node, env, function_registry, call_stack):
    function_name = call_node['callee']

    if function_name not in function_registry:
        raise InterpreterError(f"(undefined function)")

    function_def = function_registry[function_name]['definition']

    argument_values = [
        Evaluate_expression(arg, env) for arg in call_node['args']
    ]

    return run_function(function_def, argument_values, call_stack)

# Execute the program's top-level elements in source order
def execute_program(program_ast):
    function_registry.clear()
    call_stack.frames.clear()

    program_env = ScopeEnvironment(Scope(parent=None)) # Create the program's environment
    for position, node in enumerate(program_ast['body']):
        if node['type'] == 'function':
            function_name = node['name']

            if function_name in function_registry:
                raise InterpreterError(
                    f"Function '{function_name}' already defined."
                )
            function_registry[function_name] = {
                'definition': node,
                'position': position
            }
        # Execute ordinary statements 
        else:
            execute_statement(node, program_env)


def OpenFile():
   file_name = sys.argv[1]

   if not file_name.endswith(".uedge"):
      print("Error: Invalid file type")
      return None

   fd = open(file_name, 'r')

   return fd


def main():

  if len(sys.argv) < 2:
      print("Error: invalid argument count.")
      return
  
  file = OpenFile()

  if (not file):
      print("File output is None")
      return

  with file:
      program_ast = parse(file.read()) # Store AST in program_ast

  try:
      execute_program(program_ast)

  except InterpreterError as error:
      sys.stdout.flush()
      print(f"ERROR {error}", file=sys.stderr)
      sys.exit(0)
  

if __name__ == '__main__':
   main()
