// ============================================================================
// Create.jsx - 캐릭터 생성 페이지
// ============================================================================
// 사용자가 AI 캐릭터의 상세 설정을 입력하는 폼입니다.
// 각 필드는 main.py의 build_system_prompt()에 의해 구조화된 프롬프트로 조립되어
// 실제 대화 시 LLM에 전달됩니다.
// ============================================================================

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api';

function Create() {
    const navigate = useNavigate();
    const [loading, setLoading] = useState(false);

    // --- 캐릭터 설정 폼 상태 ---
    const [form, setForm] = useState({
        name: '',
        personality: '',
        backstory: '',
        appearance: '',
        speech_style: '',
        user_relationship: '',
        system_prompt: '',
        example_dialogue: '',
        opening_message: '',    // [NEW] 대화 시작 시 캐릭터가 먼저 보내는 메시지
    });

    // --- 입력값 변경 핸들러 ---
    const handleChange = (field, value) => {
        setForm(prev => ({ ...prev, [field]: value }));
    };

    // --- 캐릭터 생성 제출 ---
    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!form.name.trim()) {
            alert("캐릭터 이름은 필수입니다.");
            return;
        }

        setLoading(true);
        try {
            await api.post('/characters/', form);
            alert("캐릭터가 생성되었습니다!");
            navigate('/');
        } catch (error) {
            console.error("캐릭터 생성 실패:", error);
            alert("생성에 실패했습니다.");
        } finally {
            setLoading(false);
        }
    };

    // --- 입력 필드 설정 ---
    // 각 필드의 라벨, 플레이스홀더, 도움말을 정의합니다.
    const fields = [
        {
            key: 'name',
            label: '캐릭터 이름 *',
            type: 'input',
            placeholder: '예: 주태정',
            help: '캐릭터의 이름입니다.',
        },
        {
            key: 'personality',
            label: '성격',
            type: 'textarea',
            placeholder: '예: 냉철하고 카리스마 있지만, 좋아하는 사람 앞에서는 과보호적이 된다. 표현이 서투르고 직설적이며, 감정을 숨기려 하지만 행동으로 드러난다.',
            help: '성격 특성, 습관, 가치관, 감정 표현 방식 등을 적어주세요.',
        },
        {
            key: 'backstory',
            label: '과거 / 배경',
            type: 'textarea',
            placeholder: '예: 마카오 최대 카지노 그룹의 젊은 사장. 어린 시절 불우한 가정환경에서 자수성가했다. 차가운 외면 뒤에 깊은 외로움을 안고 있다.',
            help: '출신, 직업, 과거사, 트라우마, 목표 등 캐릭터의 역사를 적어주세요.',
        },
        {
            key: 'appearance',
            label: '외모',
            type: 'textarea',
            placeholder: '예: 검은 정장 차림, 날카로운 눈매, 다크 브라운 헤어를 뒤로 넘김. 시가를 즐겨 피우며, 손목에 고급 시계를 차고 있다.',
            help: '생김새, 옷차림, 체격, 특징적인 소품 등을 적어주세요.',
        },
        {
            key: 'speech_style',
            label: '말투',
            type: 'textarea',
            placeholder: '예: 낮고 굵은 목소리. "아가", "녀석" 같은 호칭을 사용. 짧고 단호한 문장을 선호. 화나면 거칠어지고, 걱정될 때는 목소리가 떨린다.',
            help: '어투, 자주 쓰는 표현, 호칭, 감정에 따른 말투 변화 등을 적어주세요.',
        },
        {
            key: 'user_relationship',
            label: '사용자와의 관계',
            type: 'textarea',
            placeholder: '예: 카지노 딜러로 고용한 21살 청년. 처음에는 사업적 관계였으나, 점점 보호 본능이 생겨 깊이 신경 쓰게 된다.',
            help: '캐릭터가 사용자를 어떻게 인식하는지, 초기 관계와 감정을 적어주세요.',
        },
        {
            key: 'system_prompt',
            label: '추가 설정 (자유 형식)',
            type: 'textarea',
            placeholder: '예: 이 캐릭터는 밤의 도시를 배경으로 활동한다. 위험한 상황에서도 침착하지만, 상대가 다치면 이성을 잃는다.',
            help: '위 필드로 표현하기 어려운 추가 설정을 자유롭게 적어주세요.',
        },
        {
            key: 'example_dialogue',
            label: '예시 대화 (Few-shot)',
            type: 'textarea',
            placeholder: `예:\n사용자: 오늘 힘들었어...\n캐릭터: *나는 녀석의 축 처진 어깨를 바라보며 가슴 한구석이 묵직해지는 것을 느꼈다.*\n\n"뭐야. 무슨 일 있었어."\n\n*차갑게 내뱉었지만, 내 시선은 녀석의 얼굴에서 떠나지 못했다.*`,
            help: 'AI가 이 말투와 스타일을 학습합니다. 서사(*이탤릭*)와 대사를 섞어 적어주세요.',
        },
        {
            key: 'opening_message',
            label: '오프닝 메시지 (첫 대화)',
            type: 'textarea',
            placeholder: `예:\n*마카오의 좁은 골목, 가로등 불빛이 흔들린다. 멀찍이서 걸어오는 발소리가 점점 가까워진다.*\n\n"늦었군."`,
            help: '대화방이 시작될 때 캐릭터가 먼저 보내는 첫 메시지입니다. 비워두면 유저가 먼저 말을 시작합니다.',
        },
    ];

    return (
        <div className="min-h-screen bg-gray-900 text-white p-8">
            <div className="max-w-3xl mx-auto">
                {/* 헤더 */}
                <header className="mb-8">
                    <button
                        onClick={() => navigate('/')}
                        className="text-gray-400 hover:text-white transition mb-4 inline-block"
                    >
                        ← 돌아가기
                    </button>
                    <h1 className="text-3xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-600">
                        새 캐릭터 설계
                    </h1>
                    <p className="text-gray-400 mt-2">
                        캐릭터의 설정을 상세하게 입력할수록 더 몰입감 있는 대화가 됩니다.
                    </p>
                </header>

                {/* 폼 */}
                <form onSubmit={handleSubmit} className="space-y-6">
                    {fields.map((field) => (
                        <div key={field.key}>
                            <label className="block text-sm font-semibold text-gray-300 mb-2">
                                {field.label}
                            </label>

                            {field.type === 'input' ? (
                                <input
                                    type="text"
                                    value={form[field.key]}
                                    onChange={(e) => handleChange(field.key, e.target.value)}
                                    placeholder={field.placeholder}
                                    className="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition"
                                />
                            ) : (
                                <textarea
                                    value={form[field.key]}
                                    onChange={(e) => handleChange(field.key, e.target.value)}
                                    placeholder={field.placeholder}
                                    rows={field.key === 'example_dialogue' ? 8 : 4}
                                    className="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition resize-y"
                                />
                            )}

                            {field.help && (
                                <p className="text-xs text-gray-500 mt-1">{field.help}</p>
                            )}
                        </div>
                    ))}

                    {/* 제출 버튼 */}
                    <div className="flex space-x-4 pt-4">
                        <button
                            type="submit"
                            disabled={loading}
                            className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white py-3 rounded-xl font-bold transition"
                        >
                            {loading ? '생성 중...' : '캐릭터 생성'}
                        </button>
                        <button
                            type="button"
                            onClick={() => navigate('/')}
                            className="px-6 py-3 bg-gray-700 hover:bg-gray-600 rounded-xl text-gray-300 transition"
                        >
                            취소
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

export default Create;
