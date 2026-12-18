"""Repeatable, local microbenchmark. Equal outputs checked before timing."""
from statistics import median
from time import perf_counter_ns
from focus import extract
from accelerate import kernel

def measure():
    rows=[]
    for label,b in (("100k-lines",b"normal result 0123456789\n"*99999+b"ERROR tail\n"),
                    ("long-lines",(b"X"*32000+b" ERROR\n")*100),
                    ("unicode",("器件核对通过\n"*30000+"ERROR 位置缺失\n").encode())):
        cases=[False,True]
        values=[[],[]]
        expected=extract(b,"ERROR",fast=False)
        for k in range(10):
            for flag in cases:
                start=perf_counter_ns()
                got=extract(b,"ERROR",fast=flag)
                ns=perf_counter_ns()-start
                if got!=expected: raise ValueError("结果差异 "+label)
                if k:values[int(flag)].append(ns/1e6)
            cases.reverse()
        a,c=map(median,values)
        rows.append(dict(input=label,bytes=len(b),matches=expected["matches"],equal=True,
                         python_ms=round(a,3),auto_ms=round(c,3),ratio=round(a/c,2)))
    return dict(native_available=bool(kernel()),rounds=9,scope="in-memory filter incl. SHA256, excludes model and file IO",cases=rows)
