import ast
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ASTParser:

    def __init__(self):
        self.entities: List[Dict[str, Any]] = []
        self.relationships: List[Dict[str, Any]] = []
        self.imports: Dict[str, str] = {}

    def parse_file(self, file_path: str, source_code: str) -> Dict[str, Any]:
        
        self.entities = []
        self.relationships = []
        self.imports = {}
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
            
            for item in node.body:
                self._visit_node(item, file_path, parent_module, parent_id)

        elif isinstance(node, ast.ClassDef):
            class_entity = {
                "type": "Class",
                "name": node.name,
                "file_path": file_path,
                "id": f"class:{parent_module}.{node.name}",
                "line_number": node.lineno,
                "decorators": [self._get_decorator_name(d) for d in node.decorator_list],
                "bases": [self._get_name(base) for base in node.bases],
                "docstring": ast.get_docstring(node),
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

            for item in node.body:
                self._visit_node(item, file_path, parent_module, class_entity["id"])

        elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            is_method = parent_id and parent_id.startswith("class:")
            func_type = "Method" if is_method else "Function"
            
            func_id = f"{func_type.lower()}:{parent_module}.{node.name}"

            func_entity = {
                "type": func_type,
                "name": node.name,
                "file_path": file_path,
                "id": func_id,
                "line_number": node.lineno,
                "is_async": isinstance(node, ast.AsyncFunctionDef),
                "decorators": [self._get_decorator_name(d) for d in node.decorator_list],
                "parameters": [arg.arg for arg in node.args.args],
                "docstring": ast.get_docstring(node),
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

            for decorator in node.decorator_list:
                decorator_name = self._get_decorator_name(decorator)
                if decorator_name:
                    target_id = self._resolve_id(decorator_name, parent_module, "decorator")
                    self.relationships.append(
                        {
                            "from": func_entity["id"],
                            "to": target_id,
                            "type": "DECORATED_BY",
                        }
                    )

            for child in ast.walk(node):
                if isinstance(child, ast.Call):
                    call_name = self._get_call_name(child)
                    if call_name:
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
                    "file_path": file_path,
                    "id": f"import:{import_name}",
                }
                self.entities.append(import_entity)

                if parent_id:
                    self.relationships.append(
                        {
                            "from": parent_id,
                            "to": f"module:{alias.name}",
                            "type": "IMPORTS",
                        }
                    )

        elif isinstance(node, ast.ImportFrom):
            module_name = node.module if node.module else ""
            for alias in node.names:
                import_name = alias.asname if alias.asname else alias.name
                if module_name:
                    full_name = f"{module_name}.{alias.name}"
                else:
                    full_name = alias.name
                self.imports[import_name] = full_name

                import_entity = {
                    "type": "Import",
                    "name": import_name,
                    "module": module_name,
                    "file_path": file_path,
                    "id": f"import:{import_name}",
                }
                self.entities.append(import_entity)

                if parent_id:
                    self.relationships.append(
                        {
                            "from": parent_id,
                            "to": f"module:{module_name}",
                            "type": "IMPORTS",
                        }
                    )

    def _get_name(self, node: ast.AST) -> Optional[str]:

        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_name(node.value)}.{node.attr}"
        return None

    def _get_decorator_name(self, node: ast.AST) -> Optional[str]:

        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_name(node.value)}.{node.attr}"
        elif isinstance(node, ast.Call):
            return self._get_name(node.func)
        return None

    def _get_call_name(self, node: ast.Call) -> Optional[str]:

        if isinstance(node.func, ast.Name):
            return node.func.id
        elif isinstance(node.func, ast.Attribute):
            return self._get_name(node.func)
        return None
