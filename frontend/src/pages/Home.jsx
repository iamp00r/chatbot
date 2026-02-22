import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api';

function Home() {
    const [characters, setCharacters] = useState([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    useEffect(() => {
        fetchCharacters();
    }, []);

    const fetchCharacters = async () => {
        try {
            const response = await api.get('/characters/');
            setCharacters(response.data);
        } catch (error) {
            console.error("실패:", error);
        } finally {
            setLoading(false);
        }
    };

    // [추가된 함수] 캐릭터 클릭 시 대화방 생성 및 이동
    const handleCharacterClick = async (characterId) => {
        try {
            // 1. 대화방 생성 요청
            const response = await api.post('/chats/', {
                character_id: characterId,
                session_name: "New Chat" // 나중엔 사용자가 정하게 할 수도 있음
            });

            // 2. 생성된 방 번호(id)를 받아서 채팅 화면으로 이동
            const sessionId = response.data.id;
            navigate(`/chat/${sessionId}`);

        } catch (error) {
            console.error("채팅방 생성 실패:", error);
            alert("대화방을 만들지 못했습니다.");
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
                                // [수정됨] 클릭 시 handleCharacterClick 실행
                                onClick={() => handleCharacterClick(char.id)}
                                className="bg-gray-800 p-6 rounded-2xl border border-gray-700 hover:border-blue-500 transition cursor-pointer hover:shadow-xl hover:-translate-y-1 group"
                            >
                                <div className="flex items-center space-x-4 mb-4">
                                    <div className="w-14 h-14 rounded-full bg-gradient-to-br from-gray-700 to-gray-600 flex items-center justify-center text-2xl">
                                        {char.name[0]}
                                    </div>
                                    <div>
                                        <h2 className="text-xl font-bold group-hover:text-blue-400 transition">{char.name}</h2>
                                        <span className="text-xs text-gray-500 bg-gray-900 px-2 py-1 rounded">Ver 0.1</span>
                                    </div>
                                </div>
                                <p className="text-gray-400 text-sm line-clamp-3 mb-4 bg-gray-900/50 p-3 rounded-lg">
                                    {char.system_prompt}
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
        </div>
    );
}

export default Home;