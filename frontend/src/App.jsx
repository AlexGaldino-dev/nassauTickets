import { Route, Routes } from 'react-router-dom';
import { Protegida } from './auth';
import Layout from './components/Layout';
import Home from './pages/Home';
import Totem from './pages/Totem';
import Painel from './pages/Painel';
import Login from './pages/Login';
import Atendente from './pages/Atendente';
import Gestor from './pages/Gestor';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="login" element={<Login />} />
        <Route path="atendente" element={<Protegida perfil="ATENDENTE"><Atendente /></Protegida>} />
        <Route path="gestor" element={<Protegida perfil="GESTOR"><Gestor /></Protegida>} />
        <Route path="*" element={<section className="pagina"><h1>Página não encontrada</h1></section>} />
      </Route>
      {/* Telas públicas (cliente): cabeçalho compacto, sem navegação para áreas internas */}
      <Route element={<Layout compacto />}>
        <Route path="totem" element={<Totem />} />
        <Route path="painel" element={<Painel />} />
      </Route>
    </Routes>
  );
}
