import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api';

function Home() {
    const [characters, setCharacters] = useState([]);
    const [personas, setPersonas] = useState([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    // --- 모달 상태 ---
    const [modal, setModal] = useState(null);          // 선택한 캐릭터 객체
    const [selectedPersonaId, setSelectedPersonaId] = useState('');
    const [newPersonaMode, setNewPersonaMode] = useState(false);
    const [newPersona, setNewPersona] = useState({
        name: '', personality: '', backstory: '', appearance: '', speech_style: ''
    });
    const [starting, setStarting] = useState(false);

    useEffect(() => {
        fetchAll();
    }, []);

    const fetchAll = async () => {
        try {
            const [charRes, personaRes] = await Promise.all([
                api.get('/characters/'),
                api.get('/personas/'),
            ]);
            setCharacters(charRes.data);
            setPersonas(personaRes.data);
        } catch (error) {
            console.error("불러오기 실패:", error);
        } finally {
            setLoading(false);
        }
    };

    // 캐릭터 클릭 → 모달 열기
    const openModal = (char) => {
        setModal(char);
        setSelectedPersonaId('');
        setNewPersonaMode(false);
        setNewPersona({ name: '', personality: '', backstory: '', appearance: '', speech_style: '' });
    };

    const closeModal = () => setModal(null);

    // 대화 시작
    const handleStart = async () => {
        if (!modal) return;
        setStarting(true);
        try {
            let personaId = null;

            // 신규 페르소나 생성
            if (newPersonaMode) {
                if (!newPersona.name.trim()) {
                    alert('유저 이름을 입력해주세요.');
                    setStarting(false);
                    return;
                }
                const res = await api.post('/personas/', newPersona);
                personaId = res.data.id;
                setPersonas(prev => [...prev, res.data]);
            } else if (selectedPersonaId) {
                personaId = parseInt(selectedPersonaId);
            }

            // 채팅방 생성
            const chatRes = await api.post('/chats/', {
                character_id: modal.id,
                session_name: `${modal.name}${personaId ? ' × ' + (newPersonaMode ? newPersona.name : personas.find(p => p.id === personaId)?.name) : ''}`,
                user_persona_id: personaId,
            });

            navigate(`/chat/${chatRes.data.id}`);
        } catch (error) {
            console.error("대화 시작 실패:", error);
            alert("대화방을 만들지 못했습니다.");
        } finally {
            setStarting(false);
        }
    };

    return (
        <div className="min-h-screen bg-gray-900 text-white p-8">
            <div className="max-w-6xl mx-auto">
                <header className="flex justify-between items-center mb-12">
                    <div>
                        <h1 className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-600">
                            제타 AI 연구소
                        </h1>
                        <p className="text-gray-400 mt-2">나만의 페르소나를 설계하고 실험하세요.</p>
                    </div>
                    <button
                        onClick={() => navigate('/create')}
                        className="px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-xl font-bold transition shadow-lg shadow-blue-900/20"
                    >
                        + 새 캐릭터 설계
                    </button>
                </header>

                {loading ? (
                    <div className="text-center py-20 text-gray-500 animate-pulse">데이터를 불러오는 중입니다...</div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {characters.map((char) => (
                            <div
                                key={char.id}
                                onClick={() => openModal(char)}
                                className="bg-gray-800 p-6 rounded-2xl border border-gray-700 hover:border-blue-500 transition cursor-pointer hover:shadow-xl hover:-translate-y-1 group"
                            >
                                <div className="flex items-center space-x-4 mb-4">
                                    <div className="w-14 h-14 rounded-full bg-gradient-to-br from-blue-700 to-purple-700 flex items-center justify-center text-2xl font-bold">
                                        {char.name[0]}
                                    </div>
                                    <div>
                                        <h2 className="text-xl font-bold group-hover:text-blue-400 transition">{char.name}</h2>
                                        <span className="text-xs text-gray-500 bg-gray-900 px-2 py-1 rounded">
                                            {char.opening_message ? '🎬 오프닝 있음' : '💬 대화 시작'}
                                        </span>
                                    </div>
                                </div>
                                <p className="text-gray-400 text-sm line-clamp-3 mb-4 bg-gray-900/50 p-3 rounded-lg">
                                    {char.personality || char.system_prompt || '설정 없음'}
                                </p>
                                <div className="text-xs text-gray-500 flex justify-between">
                                    <span>ID: {char.id}</span>
                                    <span>{new Date(char.created_at).toLocaleDateString()}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* ================================================================ */}
            {/* 페르소나 선택 모달                                                 */}
            {/* ================================================================ */}
            {modal && (
                <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
                    <div className="bg-gray-800 border border-gray-700 rounded-2xl w-full max-w-md shadow-2xl">

                        {/* 모달 헤더 */}
                        <div className="flex items-center justify-between p-6 border-b border-gray-700">
                            <div>
                                <h2 className="text-xl font-bold">{modal.name}와 대화 시작</h2>
                                <p className="text-sm text-gray-400 mt-1">내 캐릭터를 설정하거나 바로 시작하세요.</p>
                            </div>
                            <button onClick={closeModal} className="text-gray-500 hover:text-white text-2xl transition">✕</button>
                        </div>

                        <div className="p-6 space-y-5">
                            {/* 기존 페르소나 선택 */}
                            {personas.length > 0 && !newPersonaMode && (
                                <div>
                                    <label className="block text-sm font-semibold text-gray-300 mb-2">
                                        내 캐릭터 선택 (선택사항)
                                    </label>
                                    <select
                                        value={selectedPersonaId}
                                        onChange={(e) => setSelectedPersonaId(e.target.value)}
                                        className="w-full bg-gray-900 border border-gray-700 rounded-xl px-4 py-3 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                                    >
                                        <option value="">— 페르소나 없이 시작 —</option>
                                        {personas.map(p => (
                                            <option key={p.id} value={p.id}>{p.name}</option>
                                        ))}
                                    </select>
                                </div>
                            )}

                            {/* 신규 페르소나 생성 토글 */}
                            <button
                                type="button"
                                onClick={() => { setNewPersonaMode(!newPersonaMode); setSelectedPersonaId(''); }}
                                className="text-sm text-blue-400 hover:text-blue-300 transition underline"
                            >
                                {newPersonaMode ? '← 기존 페르소나 선택으로' : '+ 새 유저 캐릭터 만들기'}
                            </button>

                            {/* 신규 페르소나 입력폼 */}
                            {newPersonaMode && (
                                <div className="space-y-3 bg-gray-900/50 p-4 rounded-xl border border-gray-700">
                                    {[
                                        { key: 'name', label: '이름 *', placeholder: '예: 성민' },
                                        { key: 'personality', label: '성격', placeholder: '예: 조용하고 내성적인 21살' },
                                        { key: 'backstory', label: '배경', placeholder: '예: 빚을 갚기 위해 카지노에서 일하는 청년' },
                                        { key: 'appearance', label: '외모', placeholder: '예: 작은 체구, 흰 피부, 후드티를 자주 입음' },
                                        { key: 'speech_style', label: '말투', placeholder: '예: 조심스럽고 말수가 적음' },
                                    ].map(({ key, label, placeholder }) => (
                                        <div key={key}>
                                            <label className="block text-xs font-semibold text-gray-400 mb-1">{label}</label>
                                            <input
                                                type="text"
                                                value={newPersona[key]}
                                                onChange={(e) => setNewPersona(prev => ({ ...prev, [key]: e.target.value }))}
                                                placeholder={placeholder}
                                                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-sm placeholder-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                            />
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* 버튼 */}
                        <div className="flex space-x-3 p-6 pt-0">
                            <button
                                onClick={handleStart}
                                disabled={starting}
                                className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white py-3 rounded-xl font-bold transition"
                            >
                                {starting ? '시작 중...' : '대화 시작 →'}
                            </button>
                            <button
                                onClick={closeModal}
                                className="px-5 py-3 bg-gray-700 hover:bg-gray-600 rounded-xl text-gray-300 transition"
                            >
                                취소
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default Home;