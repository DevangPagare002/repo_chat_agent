import ast
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ASTParser:

    def __init__(self):
        self.entities: List[Dict[str, Any]] = []
        self.relationships: List[Dict[str, Any]] = []
        self.imports: Dict[str, str] = {}
        self.source_lines: List[str] = []

    def parse_file(self, file_path: str, source_code: str) -> Dict[str, Any]:
        
        self.entities = []
        self.relationships = []
        self.imports = {}
        self.source_lines = source_code.splitlines(keepends=True)
        module_name = file_path.replace("/", ".").replace("\\", ".").replace(".py", "")

        try:
            tree = ast.parse(source_code, filename=file_path)
            self._visit_node(tree, file_path, module_name)
        except SyntaxError as e:
            logger.warning(f"Syntax error in {file_path}: {str(e)}")
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {str(e)}")

        return {
            "entities": self.entities,
            "relationships": self.relationships,
            "file_path": file_path,
            "module_name": module_name,
        }

    def _extract_source_code(self, node: ast.AST) -> tuple:
        start_line = node.lineno
        
        if hasattr(node, 'end_lineno') and node.end_lineno:
            end_line = node.end_lineno
        elif hasattr(node, 'body') and node.body:
            end_line = self._get_last_line(node.body[-1])
        else:
            end_line = start_line
        
        if start_line <= len(self.source_lines) and end_line <= len(self.source_lines):
            source_code = ''.join(self.source_lines[start_line - 1:end_line])
        else:
            source_code = ""
        
        return source_code, start_line, end_line

    def _get_last_line(self, node: ast.AST) -> int:
        if hasattr(node, 'end_lineno') and node.end_lineno:
            return node.end_lineno
        elif hasattr(node, 'body') and node.body:
            return self._get_last_line(node.body[-1])
        elif hasattr(node, 'lineno'):
            return node.lineno
        return 0

    def _resolve_id(self, name: str, current_module: str, type_prefix: str) -> str:
        parts = name.split(".")
        root = parts[0]
        
        if root in self.imports:
            resolved_root = self.imports[root]
            if len(parts) > 1:
                suffix = ".".join(parts[1:])
                canonical_name = f"{resolved_root}.{suffix}"
            else:
                canonical_name = resolved_root
        else:
            canonical_name = f"{current_module}.{name}"
            
        return f"{type_prefix}:{canonical_name}"

    def _visit_node(
        self, node: ast.AST, file_path: str, parent_module: str, parent_id: Optional[str] = None
    ) -> None:

        if isinstance(node, ast.Module):
            module_entity = {
                "type": "Module",
                "name": parent_module,
                "file_path": file_path,
                "id": f"module:{parent_module}",
            }
            self.entities.append(module_entity)
            parent_id = module_entity["id"]
            
            docstring = ast.get_docstring(node)
            if docstring:
                self._create_docstring_entity(docstring, parent_id, file_path)
            
            for item in node.body:
                self._visit_node(item, file_path, parent_module, parent_id)

        elif isinstance(node, ast.ClassDef):
            source_code, start_line, end_line = self._extract_source_code(node)
            
            class_entity = {
                "type": "Class",
                "name": node.name,
                "file_path": file_path,
                "id": f"class:{parent_module}.{node.name}",
                "line_number": start_line,
                "end_line": end_line,
                "source_code": source_code,
                "code_length": end_line - start_line + 1,
                "decorators": [self._get_decorator_name(d) for d in node.decorator_list],
                "bases": [self._get_name(base) for base in node.bases],
            }
            self.entities.append(class_entity)

            if parent_id:
                self.relationships.append(
                    {
                        "from": parent_id,
                        "to": class_entity["id"],
                        "type": "CONTAINS",
                    }
                )

            docstring = ast.get_docstring(node)
            if docstring:
                self._create_docstring_entity(docstring, class_entity["id"], file_path)

            for decorator in node.decorator_list:
                decorator_name, decorator_args = self._get_decorator_with_args(decorator)
                if decorator_name:
                    decorator_id = self._resolve_id(decorator_name, parent_module, "decorator")
                    decorator_entity = {
                        "type": "Decorator",
                        "name": decorator_name,
                        "file_path": file_path,
                        "id": decorator_id,
                    }
                    if not any(e["id"] == decorator_id for e in self.entities):
                        self.entities.append(decorator_entity)
                    
                    relationship = {
                        "from": class_entity["id"],
                        "to": decorator_id,
                        "type": "DECORATED_BY",
                    }
                    if decorator_args:
                        relationship["arguments"] = decorator_args
                    self.relationships.append(relationship)

            for base in node.bases:
                base_name = self._get_name(base)
                if base_name:
                    target_id = self._resolve_id(base_name, parent_module, "class")
                    self.relationships.append(
                        {
                            "from": class_entity["id"],
                            "to": target_id,
                            "type": "INHERITS_FROM",
                        }
                    )
                    self.relationships.append(
                        {
                            "from": class_entity["id"],
                            "to": target_id,
                            "type": "DEPENDS_ON",
                        }
                    )

            for item in node.body:
                self._visit_node(item, file_path, parent_module, class_entity["id"])

        elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            source_code, start_line, end_line = self._extract_source_code(node)
            
            return_type = None
            if node.returns:
                return_type = self._get_annotation(node.returns)
            
            is_method = parent_id and parent_id.startswith("class:")
            func_type = "Method" if is_method else "Function"
            
            if is_method:
                class_full_name = parent_id.split(":", 1)[1]
                func_id = f"method:{class_full_name}.{node.name}"
            else:
                func_id = f"function:{parent_module}.{node.name}"

            func_entity = {
                "type": func_type,
                "name": node.name,
                "file_path": file_path,
                "id": func_id,
                "line_number": start_line,
                "end_line": end_line,
                "source_code": source_code,
                "code_length": end_line - start_line + 1,
                "is_async": isinstance(node, ast.AsyncFunctionDef),
                "return_type": return_type,
                "decorators": [self._get_decorator_name(d) for d in node.decorator_list],
            }
            self.entities.append(func_entity)

            if parent_id:
                self.relationships.append(
                    {
                        "from": parent_id,
                        "to": func_entity["id"],
                        "type": "CONTAINS",
                    }
                )

            docstring = ast.get_docstring(node)
            if docstring:
                self._create_docstring_entity(docstring, func_entity["id"], file_path)

            self._process_parameters(node.args, func_entity["id"], file_path, parent_module)

            for decorator in node.decorator_list:
                decorator_name, decorator_args = self._get_decorator_with_args(decorator)
                if decorator_name:
                    decorator_id = self._resolve_id(decorator_name, parent_module, "decorator")
                    decorator_entity = {
                        "type": "Decorator",
                        "name": decorator_name,
                        "file_path": file_path,
                        "id": decorator_id,
                    }
                    if not any(e["id"] == decorator_id for e in self.entities):
                        self.entities.append(decorator_entity)
                    
                    relationship = {
                        "from": func_entity["id"],
                        "to": decorator_id,
                        "type": "DECORATED_BY",
                    }
                    if decorator_args:
                        relationship["arguments"] = decorator_args
                    self.relationships.append(relationship)

            processed_calls = set()
            
            for child in ast.walk(node):
                if isinstance(child, ast.Call):
                    call_name = self._get_call_name(child)
                    if call_name and call_name not in processed_calls:
                        processed_calls.add(call_name)
                        
                        parts = call_name.split(".")
                        root = parts[0]
                        
                        if root in self.imports:
                            resolved_root = self.imports[root]
                            if len(parts) > 1:
                                full_name = f"{resolved_root}.{'.'.join(parts[1:])}"
                            else:
                                full_name = resolved_root
                            
                            target_id = f"callable:{full_name}"
                            self.relationships.append(
                                {
                                    "from": func_entity["id"],
                                    "to": target_id,
                                    "type": "CALLS",
                                    "call_name": call_name,
                                }
                            )
                        else:
                            target_id = self._resolve_id(call_name, parent_module, "function")
                            self.relationships.append(
                                {
                                    "from": func_entity["id"],
                                    "to": target_id,
                                    "type": "CALLS",
                                }
                            )

        elif isinstance(node, ast.Import):
            for alias in node.names:
                import_name = alias.asname if alias.asname else alias.name
                self.imports[import_name] = alias.name
                
                import_entity = {
                    "type": "Import",
                    "name": import_name,
                    "module": alias.name,
                    "imported_name": None,
                    "alias": alias.asname,
                    "file_path": file_path,
                    "id": f"import:{parent_module}.{import_name}",
                }
                self.entities.append(import_entity)

                if parent_id:
                    self.relationships.append(
                        {
                            "from": parent_id,
                            "to": import_entity["id"],
                            "type": "CONTAINS",
                        }
                    )
                    
                    self.relationships.append(
                        {
                            "from": parent_id,
                            "to": f"module:{alias.name}",
                            "type": "IMPORTS",
                            "imported_module": alias.name,
                        }
                    )
                    
                    self.relationships.append(
                        {
                            "from": parent_id,
                            "to": f"module:{alias.name}",
                            "type": "DEPENDS_ON",
                            "dependency_type": "import",
                        }
                    )

        elif isinstance(node, ast.ImportFrom):
            module_name = node.module if node.module else ""
            for alias in node.names:
                import_name = alias.asname if alias.asname else alias.name
                
                if alias.name == "*":
                    full_name = module_name
                    self.imports["*"] = module_name
                elif module_name:
                    full_name = f"{module_name}.{alias.name}"
                else:
                    full_name = alias.name
                
                self.imports[import_name] = full_name

                import_entity = {
                    "type": "Import",
                    "name": import_name,
                    "module": module_name,
                    "imported_name": alias.name,
                    "alias": alias.asname,
                    "file_path": file_path,
                    "id": f"import:{parent_module}.{import_name}",
                }
                self.entities.append(import_entity)

                if parent_id:
                    self.relationships.append(
                        {
                            "from": parent_id,
                            "to": import_entity["id"],
                            "type": "CONTAINS",
                        }
                    )
                    
                    if module_name:
                        self.relationships.append(
                            {
                                "from": parent_id,
                                "to": f"module:{module_name}",
                                "type": "IMPORTS",
                                "imported_module": module_name,
                                "imported_name": alias.name,
                            }
                        )
                        
                        self.relationships.append(
                            {
                                "from": parent_id,
                                "to": f"module:{module_name}",
                                "type": "DEPENDS_ON",
                                "dependency_type": "import",
                            }
                        )
                        
                        if alias.name != "*":
                            entity_id = f"imported:{full_name}"
                            self.relationships.append(
                                {
                                    "from": parent_id,
                                    "to": entity_id,
                                    "type": "IMPORTS_FROM",
                                    "imported_name": alias.name,
                                    "source_module": module_name,
                                }
                            )

    def _create_docstring_entity(self, docstring: str, parent_id: str, file_path: str) -> None:
        docstring_id = f"docstring:{parent_id}"
        parent_name = parent_id.split(':')[-1] if ':' in parent_id else parent_id
        docstring_entity = {
            "type": "Docstring",
            "name": f"docstring_of_{parent_name}",
            "content": docstring,
            "file_path": file_path,
            "id": docstring_id,
        }
        self.entities.append(docstring_entity)
        
        self.relationships.append(
            {
                "from": parent_id,
                "to": docstring_id,
                "type": "DOCUMENTED_BY",
            }
        )

    def _process_parameters(
        self, args: ast.arguments, func_id: str, file_path: str, parent_module: str
    ) -> None:
        all_args = []
        
        for arg in args.args:
            param_type = self._get_annotation(arg.annotation) if arg.annotation else None
            all_args.append({
                "name": arg.arg,
                "type": param_type,
                "kind": "positional_or_keyword",
            })
        
        if args.vararg:
            param_type = self._get_annotation(args.vararg.annotation) if args.vararg.annotation else None
            all_args.append({
                "name": args.vararg.arg,
                "type": param_type,
                "kind": "var_positional",
            })
        
        for arg in args.kwonlyargs:
            param_type = self._get_annotation(arg.annotation) if arg.annotation else None
            all_args.append({
                "name": arg.arg,
                "type": param_type,
                "kind": "keyword_only",
            })
        
        if args.kwarg:
            param_type = self._get_annotation(args.kwarg.annotation) if args.kwarg.annotation else None
            all_args.append({
                "name": args.kwarg.arg,
                "type": param_type,
                "kind": "var_keyword",
            })
        
        for idx, param in enumerate(all_args):
            param_id = f"parameter:{func_id}.{param['name']}"
            param_entity = {
                "type": "Parameter",
                "name": param["name"],
                "param_type": param["type"],
                "kind": param["kind"],
                "position": idx,
                "file_path": file_path,
                "id": param_id,
            }
            self.entities.append(param_entity)
            
            self.relationships.append(
                {
                    "from": func_id,
                    "to": param_id,
                    "type": "HAS_PARAMETER",
                }
            )
            
            if param["type"]:
                type_name = param["type"]
                if type_name and not type_name.startswith(("int", "str", "bool", "float", "list", "dict", "tuple", "set")):
                    type_id = self._resolve_id(type_name, parent_module, "class")
                    self.relationships.append(
                        {
                            "from": func_id,
                            "to": type_id,
                            "type": "DEPENDS_ON",
                        }
                    )

    def _get_annotation(self, node: Optional[ast.AST]) -> Optional[str]:
        if node is None:
            return None
        
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return self._get_name(node)
        elif isinstance(node, ast.Subscript):
            value = self._get_annotation(node.value)
            slice_val = self._get_annotation(node.slice)
            if value and slice_val:
                return f"{value}[{slice_val}]"
            return value
        elif isinstance(node, ast.Tuple):
            elements = [self._get_annotation(elt) for elt in node.elts]
            return ", ".join(filter(None, elements))
        elif isinstance(node, ast.Constant):
            return str(node.value)
        
        return None

    def _get_name(self, node: ast.AST) -> Optional[str]:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            value_name = self._get_name(node.value)
            if value_name:
                return f"{value_name}.{node.attr}"
            return node.attr
        return None

    def _get_decorator_name(self, node: ast.AST) -> Optional[str]:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return self._get_name(node)
        elif isinstance(node, ast.Call):
            return self._get_name(node.func)
        return None

    def _get_decorator_with_args(self, node: ast.AST) -> tuple:
        if isinstance(node, ast.Call):
            name = self._get_name(node.func)
            try:
                if hasattr(ast, 'unparse'):
                    args_str = ast.unparse(node)
                else:
                    args_str = ""
            except Exception:
                args_str = ""
            return name, args_str
        else:
            name = self._get_decorator_name(node)
            return name, ""

    def _get_call_name(self, node: ast.Call) -> Optional[str]:
        if isinstance(node.func, ast.Name):
            return node.func.id
        elif isinstance(node.func, ast.Attribute):
            return self._get_name(node.func)
        return None