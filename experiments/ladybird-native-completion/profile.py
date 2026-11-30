# SPDX-License-Identifier: BSD-2-Clause
def emit(root,base,stage,here):
 from completion_profile import emit as parser
 from document_profile import emit as document
 from window_profile import emit as window
 from scripts_profile import emit as scripts
 from frontend_profile import emit as frontend
 from element_profile import emit as element
 parser(root,base,stage);document(root,stage);window(root,stage);element(base,stage);scripts(root,base,stage);frontend(base,stage)
