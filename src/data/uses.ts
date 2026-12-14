export interface SetupGroup {
  id: 'computer' | 'desk' | 'software'
  title: string
  items: { label: string; value: string; note?: string }[]
}

export const uses: SetupGroup[] = [
  {
    id: 'computer',
    title: 'PC',
    items: [
      { label: 'CPU', value: 'AMD Ryzen 5 7500F', note: '6 cores · 12 threads · AM5' },
      { label: 'GPU', value: 'GeForce RTX 5060 Ti', note: '16 GB GDDR7' },
      { label: 'Memory', value: 'Apacer NOX RGB', note: '2 × 16 GB DDR5-6000' },
      { label: 'Board', value: 'Gigabyte B650 EAGLE AX' },
      { label: 'Boot drive', value: 'ADATA LEGEND 900', note: '512 GB · PCIe 4.0' },
      { label: 'Storage', value: 'ADATA SX6000PNP + WD Black', note: '512 GB NVMe · 1 TB HDD' },
      { label: 'Cooler', value: 'ID-COOLING SE-226-XT' },
      { label: 'PSU', value: 'Chieftronic PowerUp', note: '850 W · 80+ Gold' },
      { label: 'Case', value: 'Cougar Airface RGB' },
    ],
  },
  {
    id: 'desk',
    title: 'Desk',
    items: [
      { label: 'Display', value: 'LG UltraGear 27GR75Q-B', note: '2560 × 1440 · 165 Hz' },
      { label: 'Secondary', value: 'Xiaomi A27Qi', note: '2560 × 1440' },
      { label: 'TV', value: 'DEXP 65QCG', note: '65″ · 4K' },
      { label: 'Keyboard', value: 'ARDOR Gaming Guardian' },
      { label: 'Mouse', value: 'A4Tech Bloody W90 Max' },
      { label: 'Headphones', value: 'Beyerdynamic DT 770 Pro' },
      { label: 'Speakers', value: 'Panasonic SC-PMX90' },
      { label: 'Mic', value: 'FIFINE AM8T' },
    ],
  },
  {
    id: 'software',
    title: 'Software',
    items: [
      { label: 'Coding agent', value: 'Codex' },
      { label: 'OS', value: 'Windows 11 Pro', note: 'Build 26200' },
      { label: 'Editor', value: 'VS Code', note: 'Dark Modern' },
      { label: 'Terminal', value: 'Windows Terminal', note: 'PowerShell' },
      { label: 'Browser', value: 'Opera' },
      { label: 'Local models', value: 'LM Studio', note: 'CUDA 12.8' },
      { label: 'Art', value: 'Blender · Photoshop' },
    ],
  },
]
