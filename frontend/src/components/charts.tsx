import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, PieChart, Pie, Cell, Legend, LineChart, Line } from "recharts";
import { Card, Empty } from "./ui";
import { PALETTE } from "../utils/format";

const Box = ({ title, children, empty }: { title: string; children: any; empty: boolean }) => (
  <Card><h3 className="mb-2 text-sm font-bold text-navy">{title}</h3><div className="h-64">{empty ? <Empty text="No data for the current filters" /> : <ResponsiveContainer>{children}</ResponsiveContainer>}</div></Card>
);

export const BarBox = ({ title, data, keys = ["value"], names }: { title: string; data: any[]; keys?: string[]; names?: string[] }) => (
  <Box title={title} empty={!data?.length}>
    <BarChart data={data} margin={{ left: -15 }}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={-12} height={50} /><YAxis allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip />
      {keys.length > 1 && <Legend />}{keys.map((k, i) => <Bar key={k} dataKey={k} name={names?.[i] || k} fill={PALETTE[i + 1]} radius={[4, 4, 0, 0]} />)}</BarChart>
  </Box>
);
export const PieBox = ({ title, data }: { title: string; data: any[] }) => (
  <Box title={title} empty={!data?.length}>
    <PieChart><Pie data={data} dataKey="value" nameKey="name" outerRadius={85} innerRadius={45} label={(e: any) => e.value}>{data.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}</Pie><Tooltip /><Legend /></PieChart>
  </Box>
);
export const LineBox = ({ title, data }: { title: string; data: any[] }) => (
  <Box title={title} empty={!data?.length}>
    <LineChart data={data} margin={{ left: -15 }}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" tick={{ fontSize: 11 }} /><YAxis allowDecimals={false} tick={{ fontSize: 11 }} /><Tooltip /><Line dataKey="value" stroke="#13A89E" strokeWidth={2} dot /></LineChart>
  </Box>
);
