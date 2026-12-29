from ctypes import *
e=CDLL('libEGL.so.1')
P=c_void_p
e.eglGetPlatformDisplay.restype=P
d=P(e.eglGetPlatformDisplay(0x31DD,None,None))
a,b=c_int(),c_int()
assert e.eglInitialize(d,byref(a),byref(b))
print('EGL',a.value,b.value)
assert e.eglBindAPI(0x30A2)
e.eglCreateContext.restype=P
ctx=P(e.eglCreateContext(d,None,None,None))
assert ctx and e.eglMakeCurrent(d,None,None,ctx)
g=CDLL('libGL.so.1')
g.glGetString.restype=c_char_p
print(g.glGetString(0x1F01),g.glGetString(0x1F02))
v=CDLL('libvulkan.so.1')
class Info(Structure):
 _fields_=[('type',c_int),('next',P),('flags',c_int),('app',P),('layers',c_int),('names',P),('extensions',c_int),('ext',P)]
inst=P()
print('vkCreateInstance',v.vkCreateInstance(byref(Info(1)),None,byref(inst)))
