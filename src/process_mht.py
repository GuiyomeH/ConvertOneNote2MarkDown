# Created with mistral.ai
# Request:
# Write Python program that takes a .mht file as an input, changes <hN> markups in <hN+1>, then changes <p style=3D'margin:0in;font-family:"Calibri Light";font-size:20.0pt'> in <h1>, then remove absolute paths in "Content-Location: " rows between "file:///" and first occurence of input filename without extension and save output to a new filename
# Added Fire package use
from pdb import line_prefix

import fire
import re
import os
from bs4 import BeautifulSoup
from unidecode import unidecode


def get_mht_parts(input_filename):
    # Determine type of file
    with open(input_filename, 'r') as f:
        line_count = 0
        boundary = ''
        i_cur_part = 0
        i_cur_part_start_line = 0
        file_parts = [] # {'start_line': line_count}]
        for line in f:
            if line.startswith("Content-Type: multipart/related"):
                boundary = line.replace('Content-Type: multipart/related; boundary="', '')
                boundary = boundary.replace('"', '')
                file_parts.append({'start_line': i_cur_part_start_line, 'part_type': "text", 'encoding': 'Windows-1252'})
                # file_parts[i_cur_part]['part_type'] = "text"
                # file_parts[i_cur_part]['encoding'] = 'Windows-1252'
            elif boundary != '' and boundary in line:
                file_parts[i_cur_part]['end_line'] = line_count - 1
                i_cur_part += 1
                i_cur_part_start_line = line_count
            elif line.startswith("Content-Type: text"):
                # For future improvements: retrieve encoding from fields.
                file_parts.append({'start_line': i_cur_part_start_line, 'part_type': "text", 'encoding': 'utf-8'})
            elif line.startswith("Content-Type: image/png"):
                file_parts.append({'start_line': i_cur_part_start_line, 'part_type': "image"})
            elif line.startswith("Content-Type:"):
                print("Unhandled content type part: " + line)
                file_parts.append({'start_line': i_cur_part_start_line, 'part_type': "unhandled"})
            line_count += 1
        file_parts[i_cur_part]['end_line'] = line_count - 1
    return file_parts


def process_mht(input_filename, output_filename):
    file_parts = get_mht_parts(input_filename)

    content_merge_lines = [] = []
    for part in file_parts:
        if part['part_type'] == "text":
            part_lines = range(part['start_line'],part['end_line']+1)
            with open(input_filename, 'rb') as file:
                content_lines = file.readlines()
                pos = 0
                while pos < len(content_lines):
                    line = content_lines[pos]
                    if pos in part_lines:
                        if len(line) > 75 and line[75] == ord('='):
                            # Remove '=' and merge with the next line
                            # Further improvement to check for lines splitted in more than 2 lines.
                            merged_line = line[:75] + content_lines[pos + 1]
                            pos += 1 # Will skip next line in loop
                        else:
                            merged_line = line
                        content_merge_lines.append(merged_line.decode(part['encoding'], errors='replace'))
                    pos += 1
        else:
            part_lines = range(part['start_line'], part['end_line']+1)
            with open(input_filename, 'r') as file:
                for pos, l_num in enumerate(file):
                    if pos in part_lines:
                        content_merge_lines.append(l_num)
    new_content = ''.join(content_merge_lines)

    # For future improvement: get the different parts and adapt reading depending on part type.
    # Header should be decoded with 'Windows-1252'
    # with open(input_filename, 'rb') as file:
    #     content_lines = file.readlines()
    #
    #     # Remove character '=' if last of line and position 77 and merge with next line
    #     content_merge_lines = []
    #     i = 0
    #     while i < len(content_lines):
    #         line = content_lines[i]
    #         if len(line) > 75 and line[75] == ord('='):
    #             # Remove '=' and merge with the next line
    #             # merged_line = line[:75] + line[76:].rstrip('\n') + content_lines[i + 1]
    #             merged_line = line[:75] + content_lines[i + 1]
    #             i += 2  # Skip the next line as it's merged
    #         else:
    #             merged_line = line
    #             i += 1
    #         content_merge_lines.append(merged_line.decode('utf-8', errors='replace'))
    #     new_content = ''.join(content_merge_lines)

    # Remove absolute paths in Content-Location
    base_name = os.path.splitext(os.path.basename(input_filename))[0]
    base_name_no_accents = unidecode(base_name)
    content_lines = new_content.split('\n')
    new_content_lines = []
    for line in content_lines:
        if 'Content-Location:' in line:
            # Remove everything between file:/// and the first occurrence of the base name
            match = re.search(r'(file:///)(.*?)(' + re.escape(base_name_no_accents) + ')', line)
            if match:
                line = line.replace(match.group(2), '')
        new_content_lines.append(line)
    new_content = '\n'.join(new_content_lines)

    # Replace '=3D' per '=' to avoid issues with BeautifulSoup parsing
    transformed_lines = []
    content_lines = new_content.split('\n')
    for line in content_lines:
        transformed_line = line.replace('=3D', '=')
        transformed_lines.append(transformed_line)
    new_content = '\n'.join(transformed_lines)

    # Reconstruct the body parts
    new_body_parts = []
    part = new_content
    if 'Content-Type: text/html' in part:
        # Parse HTML and process tags
        soup = BeautifulSoup(part, 'html.parser')

        # Increment all hN tags by 1
        for h in soup.find_all(re.compile('^h[1-6]$')):
            level = int(h.name[1])
            if level < 6:
                h.name = f'h{level + 1}'

        # Replace specific p tags with h1
        for p in soup.find_all('p'):
            if p.has_attr('style') and 'font-family:"Calibri Light";font-size:20.0pt' in p['style']:
                p.name = 'h1'
                del p['style']

        # Rebuild the part
        # new_part = boundary + str(soup)
        new_part = str(soup)
        new_body_parts.append(new_part)
    else:
        # new_body_parts.append(boundary + part)
        new_body_parts.append(part)

    # Combine everything
    new_content = ''.join(new_body_parts)

    # Write the output file
    with open(output_filename, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new_content)

# Example usage:
# input_filename = 'input.mht'
# output_filename = 'output.mht'
# process_mht(input_filename, output_filename)

if __name__ == '__main__':
  fire.Fire(process_mht)