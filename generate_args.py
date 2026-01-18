import yaml
import subprocess
import os

def load_sequences(fasta_path):
    """
    Parses the MEGARes fasta file into a dictionary.
    Converts headers from 'MEG_ID|Group|...' to 'MEG_IDxxGroupxx...' 
    to match the YAML.
    """
    sequences = {}
    current_header = None
    current_seq = []
    
    with open(fasta_path, 'r') as f:
        for line in f:
            if line.startswith('>'):
                if current_header:
                    # Process the previous entry
                    # Remove '>' and newline, then convert pipes to 'xx'
                    key = current_header[1:].strip().replace('|', 'xx')
                    sequences[key] = "".join(current_seq)
                
                current_header = line
                current_seq = []
            else:
                current_seq.append(line.strip())
        
        if current_header:
            key = current_header[1:].strip().replace('|', 'xx')
            sequences[key] = "".join(current_seq)
            
    return sequences

def simulate_args(yaml_path, fasta_path, output_file):
    print("Loading sequences...")
    seq_db = load_sequences(fasta_path)
    
    print("Loading configuration...")
    with open(yaml_path, 'r') as f:
        config = yaml.safe_load(f)

    if os.path.exists(output_file):
        os.remove(output_file)

    # Iterate config instances
    for instance in config['instances']:
        genomes = instance.get('genomes', [])
        coverages = instance.get('coverages', [])

        # Zip them to process pairs
        for gene_id, coverage in zip(genomes, coverages):
            if gene_id not in seq_db:
                print(f"Warning: Gene ID {gene_id} not found in FASTA database. Skipping.")
                continue

            # temporary fasta file for gene
            temp_ref = "temp_reference.fasta"
            with open(temp_ref, 'w') as tf:
                tf.write(f">{gene_id}\n")
                tf.write(seq_db[gene_id] + "\n")

            # onstruct the badread command
            cmd = (
                f"badread simulate "
                f"--quantity {coverage}x "
                f"--length 1500,200 "
                f"--reference {temp_ref} >> {output_file}"
            )

            print(f"Generating reads for {gene_id} at {coverage}x...")
            try:
                subprocess.run(cmd, shell=True, check=True)
            except subprocess.CalledProcessError as e:
                print(f"Error running badread for {gene_id}: {e}")

            # clean temp file
            if os.path.exists(temp_ref):
                os.remove(temp_ref)

    print(f"\nSimulation complete! All reads concatenated into {output_file}")

if __name__ == "__main__":
    YAML_FILE = 'auto_config_megares.yaml'
    FASTA_FILE = 'megares_database_v3.00.fasta'
    OUTPUT_FILE = 'simulated_reads.fastq'
    
    simulate_args(YAML_FILE, FASTA_FILE, OUTPUT_FILE)