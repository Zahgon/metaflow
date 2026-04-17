from metaflow.plugins.env_escape.override_decorators import (
    local_override,
    local_getattr_override,
    local_setattr_override,
    remote_override,
    remote_getattr_override,
    remote_setattr_override,
    local_exception_deserialize,
    remote_exception_serialize,
)


@local_override({"test_lib.TestClass1": "print_value"})
def local_print_value(stub, func):
    pass


@remote_override({"test_lib.TestClass1": "print_value"})
def remote_print_value(obj, func):
    pass


@local_getattr_override({"test_lib.TestClass1": "override_value"})
def local_get_value2(stub, name, func):
    pass


@remote_getattr_override({"test_lib.TestClass1": "override_value"})
def remote_get_value2(obj, name):
    pass


@local_setattr_override({"test_lib.TestClass1": "override_value"})
def local_set_value2(stub, name, func, v):
    pass


@remote_setattr_override({"test_lib.TestClass1": "override_value"})
def remote_set_value2(obj, name, v):
    pass


@local_override({"test_lib.TestClass1": "unsupported_method"})
def unsupported_method(stub, func, *args, **kwargs):
    pass


@local_exception_deserialize("test_lib.SomeException")
def some_exception_deserialize(ex, json_obj):
    pass


@remote_exception_serialize("test_lib.SomeException")
def some_exception_serialize(ex):
    pass


@local_exception_deserialize("test_lib.ExceptionAndClass")
def exception_and_class_deserialize(ex, json_obj):
    pass


@remote_exception_serialize("test_lib.ExceptionAndClass")
def exception_and_class_serialize(ex):
    pass


@local_exception_deserialize("test_lib.ExceptionAndClassChild")
def exception_and_class_child_deserialize(ex, json_obj):
    pass


@remote_exception_serialize("test_lib.ExceptionAndClassChild")
def exception_and_class_child_serialize(ex):
    pass
