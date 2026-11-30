# SPDX-License-Identifier: BSD-2-Clause
"""Map URL characters to physical QMP keys, preserving case and punctuation."""
def keys_for_character(c):
 if len(c)!=1:raise ValueError('one character required')
 if 'A'<=c<='Z':return ('shift',c.lower())
 if c.isascii() and c.isalnum():return (c,)
 plain={'/':'slash','-':'minus','.':'dot',';':'semicolon','=':'equal',',':'comma','[':'bracket_left',']':'bracket_right',' ':'spc'}
 if c in plain:return (plain[c],)
 shifted={':':'semicolon','?':'slash','_':'minus','+':'equal','<':'comma','>':'dot','{':'bracket_left','}':'bracket_right'}
 shifted.update(dict(zip('!@#$%^&*()','1234567890')))
 if c in shifted:return ('shift',shifted[c])
 raise ValueError('unsupported URL character: '+repr(c))
