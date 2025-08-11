#!/usr/bin/env python3
"""
HiPC Conference Analysis - Parallel Parsing of DBLP XML Dump
Uses multiprocessing for faster parsing on multi-core systems
Requires lxml: pip install lxml
Download dblp.xml.gz and dblp.dtd from https://dblp.uni-trier.de/xml/
Unzip dblp.xml.gz to dblp.xml, place dblp.dtd in the same directory
"""

import lxml.etree as ET
import re
from collections import defaultdict
import pandas as pd
import time
import sys
import os
from multiprocessing import Pool, cpu_count

class HiPCAnalysisParallel:
    def __init__(self, xml_file='dblp.xml', dtd_file='dblp.dtd'):
        self.xml_file = xml_file
        self.dtd_file = dtd_file  # Ensure DTD is in the same directory
        self.conference_authors = defaultdict(set)
        self.conference_papers = defaultdict(list)
        self.start_year = 2019
        self.end_year = 2024
        
        # Venue matching patterns - regex for flexibility, case-insensitive
        # Removed required year pattern as booktitle in DBLP XML uses short names without year
        self.venue_patterns = {
            'HiPC': r'(HiPC|International Conference on High Performance Computing|High Performance Computing)',
            'SC': r'(SC |SC\'|Supercomputing|International Conference for High Performance Computing, Networking, Storage and Analysis|IEEE\/ACM International Conference on High Performance Computing)',
            'ICS': r'(ICS |International Conference on Supercomputing)',
            'HPDC': r'(HPDC|High-Performance Distributed Computing|International Symposium on High-Performance Distributed Computing)',
            'IPDPS': r'(IPDPS|International Parallel and Distributed Processing Symposium)',
            'ICPP': r'(ICPP|International Conference on Parallel Processing)',
            'Cluster': r'(CLUSTER|IEEE International Conference on Cluster Computing|International Conference on Cluster Computing)',
            'CCGrid': r'(CCGrid|CCGRID|Cluster, Cloud and Grid Computing|International Symposium on Cluster, Cloud and Grid Computing)',
            'EuroPar': r'(Euro-Par|EuroPar|European Conference on Parallel Processing|European Conference on Parallel and Distributed Computing)'
        }
        
        # Compile regex for speed
        self.compiled_patterns = {conf: re.compile(pattern, re.IGNORECASE) for conf, pattern in self.venue_patterns.items()}
        
        # Tags to process
        self.entry_tags = [b'article', b'inproceedings', b'proceedings']
    
    def extract_entries(self, data):
        """Extract byte slices for each entry in the XML"""
        entries = []
        pos = data.find(b'<dblp>')
        if pos == -1:
            raise ValueError("No <dblp> tag found")
        pos += len(b'<dblp>')
        
        total_len = len(data)
        entry_count = 0
        
        while pos < total_len:
            # Find next opening tag
            start = data.find(b'<', pos)
            if start == -1:
                break
            
            # Find end of tag name
            space = data.find(b' ', start)
            close = data.find(b'>', start)
            if space == -1 or close == -1:
                pos = close + 1 if close != -1 else total_len
                continue
            
            tag_end = min(space, close)
            tag = data[start+1:tag_end]
            
            if tag in self.entry_tags:
                # Find closing tag
                closing = b'</' + tag + b'>'
                end = data.find(closing, start)
                if end == -1:
                    pos = total_len
                    break
                end += len(closing)
                
                # Extract slice
                entries.append(data[start:end])
                entry_count += 1
                if entry_count % 100000 == 0:
                    print(f"Extracted {entry_count:,} entries...")
                
                pos = end
            else:
                # Skip other tags
                pos = data.find(b'>', start) + 1
        
        print(f"Total entries extracted: {len(entries):,}")
        return entries
    
    def process_entry(self, chunk):
        """Process a single entry byte slice - run in parallel"""
        local_authors = defaultdict(set)
        local_papers = defaultdict(list)
        
        try:
            # Wrap the chunk in a full XML structure with DOCTYPE to resolve entities
            # Assume dblp.dtd is in the current working directory
            wrapped_chunk = b'<?xml version="1.0" encoding="ISO-8859-1"?>\n<!DOCTYPE dblp SYSTEM "dblp.dtd">\n<dblp>' + chunk + b'</dblp>'
            
            # Parse the wrapped XML
            root = ET.fromstring(wrapped_chunk)
            # The actual entry is the first (and only) child of <dblp>
            elem = root[0] if len(root) > 0 else None
            if elem is None:
                return local_authors, local_papers
            
            venue = (elem.findtext('booktitle') or elem.findtext('journal') or elem.findtext('title') or '').strip()
            year_str = elem.findtext('year') or ''
            title = elem.findtext('title') or ''
            
            try:
                year = int(year_str)
                if year < self.start_year or year > self.end_year:
                    return local_authors, local_papers
            except ValueError:
                return local_authors, local_papers
            
            # Extract authors
            authors = [author.text for author in elem.findall('author') if author.text]
            if not authors or not venue:
                return local_authors, local_papers
            
            # Clean author names
            cleaned_authors = set()
            for a in authors:
                a = a.strip()
                a = re.sub(r'\s+\d{4}$', '', a).strip()
                if a:
                    cleaned_authors.add(a)
            
            if not cleaned_authors:
                return local_authors, local_papers
            
            # Match venue
            matched_conf = None
            for conf, pattern in self.compiled_patterns.items():
                if pattern.search(venue):
                    matched_conf = conf
                    break
            
            if matched_conf:
                local_authors[matched_conf].update(cleaned_authors)
                local_papers[matched_conf].append({
                    'title': title.strip(),
                    'year': year,
                    'venue': venue
                })
            
            return local_authors, local_papers
        
        except Exception as e:
            # For debugging: print(f"Parse error: {e}")
            return local_authors, local_papers
    
    def parse_xml_parallel(self, num_processes=None):
        print(f"\nLoading {self.xml_file} into memory...")
        start_time = time.time()
        
        with open(self.xml_file, 'rb') as f:
            data = f.read()
        
        print(f"Loaded {len(data)/1e9:.1f} GB in {time.time() - start_time:.1f} seconds")
        
        print("\nExtracting entries...")
        extract_start = time.time()
        entries = self.extract_entries(data)
        print(f"Extraction complete in {time.time() - extract_start:.1f} seconds")
        
        if num_processes is None:
            num_processes = max(1, cpu_count() - 1)  # Leave one core free
        
        print(f"\nParallel parsing with {num_processes} processes...")
        parse_start = time.time()
        
        with Pool(num_processes) as pool:
            results = pool.map(self.process_entry, entries)
        
        # Merge results
        merged_authors = defaultdict(set)
        merged_papers = defaultdict(list)
        
        for local_authors, local_papers in results:
            for conf, auths in local_authors.items():
                merged_authors[conf].update(auths)
            for conf, papers in local_papers.items():
                merged_papers[conf].extend(papers)
        
        self.conference_authors = merged_authors
        self.conference_papers = merged_papers
        
        print(f"Parallel parse complete in {time.time() - parse_start:.1f} seconds")
        print(f"Total time: {time.time() - start_time:.1f} seconds")
    
    def calculate_overlap(self):
        hipc_authors = self.conference_authors.get('HiPC', set())
        
        if not hipc_authors:
            print("ERROR: No HiPC data found in XML")
            return pd.DataFrame()
        
        print(f"\nHiPC: {len(hipc_authors):,} unique authors")
        
        overlap_data = []
        
        for conf in sorted(self.venue_patterns.keys()):
            if conf != 'HiPC':
                conf_authors = self.conference_authors.get(conf, set())
                if conf_authors:
                    overlap = len(hipc_authors & conf_authors)
                    union = len(hipc_authors | conf_authors)
                    jaccard = overlap / union if union > 0 else 0
                    overlap_data.append({
                        'Conference': conf,
                        'Overlap': overlap,
                        'Jaccard': jaccard,
                        'HiPC_Authors': len(hipc_authors),
                        'Conf_Authors': len(conf_authors),
                        'Overlap_Pct': (overlap / len(hipc_authors) * 100) if hipc_authors else 0
                    })
        
        df = pd.DataFrame(overlap_data)
        if not df.empty:
            df = df.sort_values('Overlap', ascending=False)
            
            print("\nCommunity Overlap Results (2019-2024):")
            print("-" * 70)
            print("Conference | Overlap Authors | % of HiPC | Jaccard Similarity")
            print("-" * 70)
            for _, row in df.iterrows():
                print(f"{row['Conference']:10s} | {row['Overlap']:14,d} | {row['Overlap_Pct']:8.1f}% | {row['Jaccard']:7.3f}")
        
        return df
    
    def generate_report(self, overlap_df):
        print("\n" + "="*70)
        print("HiPC COMMUNITY ANALYSIS REPORT (Parallel Local DBLP XML)")
        print("="*70)
        
        print("\n1. DATA SUMMARY (2019-2024)")
        print("-" * 50)
        for conf in sorted(self.venue_patterns.keys()):
            authors = len(self.conference_authors.get(conf, set()))
            papers = len(self.conference_papers.get(conf, []))
            print(f"{conf:10s}: {papers:5,d} papers, {authors:5,d} unique authors")
        
        print("\n2. COMMUNITY OVERLAP WITH HiPC")
        print("-" * 50)
        if not overlap_df.empty:
            print("Sorted by overlap size:")
            for _, row in overlap_df.iterrows():
                print(f" • HiPC ∩ {row['Conference']:8s}: {row['Overlap']:4,d} authors ({row['Overlap_Pct']:5.1f}% of HiPC authors)")
        else:
            print("No overlap data available")
        
        print("\n3. NOTES")
        print("-" * 50)
        print("• Parallel processing for speed on multi-core CPUs")
        print("• Full DBLP dataset - complete data, no limits")
        print("• Author names cleaned of disambiguators")
        print("• Overlap based on exact name matching")
        print("• Each entry wrapped with DOCTYPE to resolve entities using dblp.dtd")
        print("• Ensure dblp.dtd is in the current directory")
        print("• Updated venue patterns to match DBLP XML booktitle formats (short names without year)")
        
        print("\n" + "="*70)

def main():
    if len(sys.argv) > 1:
        xml_file = sys.argv[1]
    else:
        xml_file = 'dblp.xml'
    
    # Optional: specify num_processes, e.g., 128
    num_processes = None  # Auto-detect, or set to 128
    
    analyzer = HiPCAnalysisParallel(xml_file)
    analyzer.parse_xml_parallel(num_processes)
    overlap_df = analyzer.calculate_overlap()
    analyzer.generate_report(overlap_df)
    
    # Save to CSV
    overlap_df.to_csv('hipc_overlap.csv', index=False)
    print("\nSaved overlap data to hipc_overlap.csv")

if __name__ == "__main__":
    main()
