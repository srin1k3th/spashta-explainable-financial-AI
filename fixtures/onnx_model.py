"""CPU inference shared by the credit workspace and the training check."""
import numpy as np
import onnxruntime as ort


def session(data):
    options=ort.SessionOptions()
    options.intra_op_num_threads=1
    options.inter_op_num_threads=1
    runtime=ort.InferenceSession(data,sess_options=options,providers=["CPUExecutionProvider"])
    return lambda x:runtime.run(None,{runtime.get_inputs()[0].name:np.asarray(x,dtype=np.float32)})[1][:,1]
