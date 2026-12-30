"""User-bound Windows DPAPI storage. Never print the plaintext credential.

On non-Windows hosts (for example Streamlit Community Cloud) the Windows DPAPI
store is unavailable; supply METDESK_TOKEN through the environment or
Streamlit secrets instead. Importing this module must stay safe on Linux.
"""
import argparse
import ctypes
import json
import os
from pathlib import Path
import sys

SECRET_FILE=Path.home()/'.config/opencode/secrets/metdesk.dpapi'


def crypt(data, decrypt=False):
    if os.name!='nt':
        raise RuntimeError('This credential store requires Windows DPAPI')
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_=[('size',wintypes.DWORD),('data',ctypes.POINTER(ctypes.c_ubyte))]

    buffer=ctypes.create_string_buffer(data)
    source=Blob(len(data),ctypes.cast(buffer,ctypes.POINTER(ctypes.c_ubyte)))
    result=Blob()
    api=ctypes.WinDLL('crypt32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.LocalFree.argtypes=[wintypes.HLOCAL]
    kernel.LocalFree.restype=wintypes.HLOCAL
    function=api.CryptUnprotectData if decrypt else api.CryptProtectData
    function.argtypes=[ctypes.POINTER(Blob),ctypes.c_void_p if decrypt else wintypes.LPCWSTR,
                       ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(Blob)]
    function.restype=wintypes.BOOL
    description=None if decrypt else 'MetDesk Weather API'
    if not function(ctypes.byref(source),description,None,None,None,1,ctypes.byref(result)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(result.data,result.size)
    finally:
        kernel.LocalFree(ctypes.cast(result.data,wintypes.HLOCAL))


def load_token():
    if os.name!='nt' or not SECRET_FILE.exists():
        return ''
    return crypt(SECRET_FILE.read_bytes(),decrypt=True).decode('utf-8')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--store-stdin',action='store_true')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    if args.store_stdin:
        if SECRET_FILE.exists():
            parser.error('An encrypted credential already exists; inspect before replacing it')
        token=sys.stdin.readline().strip()
        token=token[4:].strip() if token.lower().startswith('jwt ') else token
        if not token:
            parser.error('Missing token')
        ciphertext=crypt(token.encode('utf-8'))
        SECRET_FILE.parent.mkdir(parents=True,exist_ok=True)
        with SECRET_FILE.open('xb') as file:
            file.write(ciphertext)
        if load_token()!=token:
            raise RuntimeError('Encrypted credential verification failed')
        print(json.dumps({'storedEncrypted':True,'verified':True,'path':str(SECRET_FILE)}))
    elif args.check:
        print(json.dumps({'exists':SECRET_FILE.exists(),'decryptable':bool(load_token())}))
    else:
        parser.error('Choose --store-stdin or --check')


if __name__=='__main__':
    main()
