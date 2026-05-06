import struct
import os
from PIL import Image
import texture2ddecoder

def ktx_to_png():
    path = input("KTX path: ").strip('"').strip("'")
    if not os.path.exists(path): return
    output_png = os.path.splitext(path)[0] + ".png"
    
    with open(path, 'rb') as f:
        header = f.read(64)
        if len(header) < 64: return
        
        magic = header[:12]
        endianness = struct.unpack('<I', header[12:16])[0]
        gl_type = struct.unpack('<I', header[16:20])[0]
        gl_type_size = struct.unpack('<I', header[20:24])[0]
        gl_format = struct.unpack('<I', header[24:28])[0]
        gl_internal_format = struct.unpack('<I', header[28:32])[0]
        gl_base_internal_format = struct.unpack('<I', header[32:36])[0]
        width = struct.unpack('<I', header[36:40])[0]
        height = struct.unpack('<I', header[40:44])[0]
        bytes_of_kv = struct.unpack('<I', header[60:64])[0]

        print("-" * 30)
        print(f"Header Details (Original):")
        print(f"  Magic: {magic}")
        print(f"  Internal Format: {hex(gl_internal_format)}")
        print(f"  Dimensions: {width}x{height}")
        
        kv_data = f.read(bytes_of_kv)
        i = 0
        while i < len(kv_data):
            kv_size = struct.unpack('<I', kv_data[i:i+4])[0]
            kv_payload = kv_data[i+4:i+4+kv_size]
            try:
                parts = kv_payload.split(b'\x00', 1)
                key = parts[0].decode('utf-8', 'ignore')
                val = parts[1].decode('utf-8', 'ignore') if len(parts) > 1 else ""
                print(f"  Metadata: {key} = {val}")
            except: pass
            i += 4 + kv_size + (3 - ((kv_size + 3) % 4))

        f.seek(64 + bytes_of_kv)
        size_data = f.read(4)
        if not size_data: return
        image_size = struct.unpack('<I', size_data)[0]
        data = f.read(image_size)

    if gl_internal_format == 0x8D64:
        decoded = texture2ddecoder.decode_etc1(data, width, height)
    elif 0x93B0 <= gl_internal_format <= 0x93BD:
        astc_formats = {0x93B0:(4,4), 0x93B1:(5,4), 0x93B2:(5,5), 0x93B3:(6,5), 0x93B4:(6,6), 0x93B5:(8,5), 0x93B6:(8,6), 0x93B7:(8,8), 0x93B8:(10,5)}
        bx, by = astc_formats[gl_internal_format]
        decoded = texture2ddecoder.decode_astc(data, width, height, bx, by)
    else:
        decoded = data

    img = Image.frombytes("RGBA", (width, height), decoded)
    r, g, b, a = img.split()
    img = Image.merge("RGBA", (b, g, r, a)).transpose(Image.FLIP_TOP_BOTTOM)
    img.save(output_png)
    print(f"Saved PNG: {output_png}")
    print("-" * 30)

def png_to_ktx():
    path = input("PNG path: ").strip('"').strip("'")
    if not os.path.exists(path): return
    output_ktx = os.path.splitext(path)[0] + ".ktx"
    
    img = Image.open(path).convert("RGBA").transpose(Image.FLIP_TOP_BOTTOM)
    r, g, b, a = img.split()
    img = Image.merge("RGBA", (b, g, r, a))
    width, height = img.size
    pixel_data = img.tobytes()

    kv_key = b"KTXorientation"
    kv_value = b"S=r,T=d"
    kv_pair = kv_key + b"\x00" + kv_value + b"\x00"
    kv_entry = struct.pack('<I', len(kv_pair)) + kv_pair
    padding = (4 - (len(kv_entry) % 4)) % 4
    kv_block = kv_entry + (b'\x00' * padding)

    header = struct.pack(
        '<12sIIIIIIIIIIII',
        b'\xABKTX 11\xBB\r\n\x1A\n',
        0x04030201, 
        0x1401,     
        1,       
        0x1908,  
        0x8058,  
        0x1908,   
        width, height, 0, 0, 1, len(kv_block)
    )

    with open(output_ktx, 'wb') as f:
        f.write(header)
        f.write(kv_block)
        f.write(struct.pack('<I', len(pixel_data)))
        f.write(pixel_data)
    print(f"Saved KTX: {output_ktx}")

mode = input("[1]: KTX to PNG\n[2]: PNG to KTX\nChoice: ")
if mode == '1':
    ktx_to_png()
elif mode == '2':
    png_to_ktx()
